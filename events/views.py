from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.shortcuts import get_object_or_404
from django.db.models import Q
import logging

from .models import Event, RSVP, Review, UserProfile
from .serializers import EventSerializer, RSVPSerializer, ReviewSerializer, UserProfileSerializer
from .permissions import IsOrganizerOrReadOnly, CanViewPrivateEvent
from .filters import EventFilter
from .tasks import send_event_created_email, send_rsvp_notification_email

logger = logging.getLogger(__name__)


class EventViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Event model
    - POST /events/: Create a new event (authenticated users only)
    - GET /events/: List all public events (with pagination)
    - GET /events/{id}/: Get details of a specific event
    - PUT /events/{id}/: Update an event (only the organizer can edit)
    - DELETE /events/{id}/: Delete an event (only the organizer)
    """
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    permission_classes = [IsOrganizerOrReadOnly, CanViewPrivateEvent]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = EventFilter
    search_fields = ['title', 'description', 'location', 'organizer__username']
    ordering_fields = ['created_at', 'start_time', 'title']
    ordering = ['-created_at']

    def get_queryset(self):
        """Filter queryset based on event visibility"""
        queryset = Event.objects.all()
        user = self.request.user

        if user.is_authenticated:
            # Authenticated users can see:
            # - All public events
            # - Private events they organized
            # - Private events they have RSVP'd to
            queryset = queryset.filter(
                Q(is_public=True) |
                Q(organizer=user) |
                Q(rsvps__user=user, is_public=False)
            ).distinct()
        else:
            # Unauthenticated users can only see public events
            queryset = queryset.filter(is_public=True)

        return queryset

    def get_serializer_context(self):
        """Add request to serializer context"""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def perform_create(self, serializer):
        """Create event and send email notification"""
        # Ensure user is authenticated
        if not self.request.user or not self.request.user.is_authenticated:
            from rest_framework.exceptions import NotAuthenticated
            raise NotAuthenticated("Authentication required to create events.")
        
        event = serializer.save(organizer=self.request.user)
        # Send email notification asynchronously (if Celery/Redis is available)
        if event.organizer.email:
            try:
                send_event_created_email.delay(
                    event.id,
                    event.organizer.email,
                    event.organizer.username
                )
            except Exception as e:
                # If Celery/Redis is not available, log error but don't fail the request
                # The event is still created successfully
                logger.warning(f"Could not send email notification: {e}. Event created successfully.")

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def rsvp(self, request, pk=None):
        """
        POST /events/{event_id}/rsvp/: RSVP to an event
        Allows authenticated users to RSVP to private events via shared links
        """
        # Get event directly (bypassing permission check for RSVP action)
        # This allows users to RSVP to private events even if they haven't viewed them yet
        event = get_object_or_404(Event, pk=pk)
        user = request.user

        # Get or create RSVP
        rsvp, created = RSVP.objects.get_or_create(
            event=event,
            user=user,
            defaults={'status': 'Maybe'}
        )

        # Update status if provided
        status_value = request.data.get('status', 'Maybe')
        if status_value in ['Going', 'Maybe', 'Not Going']:
            rsvp.status = status_value
            rsvp.save()

            # Send email notification asynchronously (if Celery/Redis is available)
            if user.email:
                try:
                    send_rsvp_notification_email.delay(
                        event.id,
                        user.email,
                        user.username,
                        rsvp.status
                    )
                except Exception as e:
                    # If Celery/Redis is not available, log error but don't fail the request
                    logger.warning(f"Could not send RSVP email notification: {e}. RSVP created successfully.")

        serializer = RSVPSerializer(rsvp, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK if not created else status.HTTP_201_CREATED)

    @action(detail=True, methods=['patch'], permission_classes=[IsAuthenticated], url_path='rsvp/(?P<user_id>[^/.]+)', url_name='update-rsvp')
    def update_rsvp(self, request, pk=None, user_id=None):
        """
        PATCH /events/{event_id}/rsvp/{user_id}/: Update RSVP status
        Only the user themselves or the event organizer can update RSVP
        """
        event = self.get_object()
        user = get_object_or_404(request.user.__class__, pk=user_id)

        # Check permission: user can update their own RSVP, or organizer can update any RSVP
        if user != request.user and event.organizer != request.user:
            return Response(
                {'detail': 'You do not have permission to update this RSVP.'},
                status=status.HTTP_403_FORBIDDEN
            )

        rsvp = get_object_or_404(RSVP, event=event, user=user)
        status_value = request.data.get('status')
        
        if status_value not in ['Going', 'Maybe', 'Not Going']:
            return Response(
                {'detail': 'Invalid status. Must be one of: Going, Maybe, Not Going'},
                status=status.HTTP_400_BAD_REQUEST
            )

        rsvp.status = status_value
        rsvp.save()

        # Send email notification asynchronously (if Celery/Redis is available)
        if user.email:
            try:
                send_rsvp_notification_email.delay(
                    event.id,
                    user.email,
                    user.username,
                    rsvp.status
                )
            except Exception as e:
                # If Celery/Redis is not available, log error but don't fail the request
                logger.warning(f"Could not send RSVP email notification: {e}. RSVP updated successfully.")

        serializer = RSVPSerializer(rsvp, context={'request': request})
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def reviews(self, request, pk=None):
        """
        POST /events/{event_id}/reviews/: Add a review for an event
        """
        event = self.get_object()
        user = request.user

        # Check if user already reviewed this event
        if Review.objects.filter(event=event, user=user).exists():
            return Response(
                {'detail': 'You have already reviewed this event.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ReviewSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save(event=event, user=user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @reviews.mapping.get
    def list_reviews(self, request, pk=None):
        """
        GET /events/{event_id}/reviews/: List all reviews for an event
        """
        event = self.get_object()
        reviews = Review.objects.filter(event=event)
        serializer = ReviewSerializer(reviews, many=True, context={'request': request})
        return Response(serializer.data)


class RSVPViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for RSVP model (read-only, create/update handled in EventViewSet)
    """
    queryset = RSVP.objects.all()
    serializer_class = RSVPSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Users can only see their own RSVPs"""
        return RSVP.objects.filter(user=self.request.user)


class ReviewViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for Review model (read-only, create handled in EventViewSet)
    """
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        """Show all reviews for public events, or user's reviews for private events"""
        queryset = Review.objects.all()
        user = self.request.user

        if user.is_authenticated:
            # Users can see reviews for events they organized or RSVP'd to
            queryset = queryset.filter(
                Q(event__is_public=True) |
                Q(event__organizer=user) |
                Q(event__rsvps__user=user)
            ).distinct()
        else:
            # Unauthenticated users can only see reviews for public events
            queryset = queryset.filter(event__is_public=True)

        return queryset


class UserProfileViewSet(viewsets.ModelViewSet):
    """
    ViewSet for UserProfile model
    """
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Users can only see/edit their own profile"""
        return UserProfile.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        """Create or update user profile"""
        profile, created = UserProfile.objects.get_or_create(
            user=self.request.user,
            defaults=serializer.validated_data
        )
        if not created:
            for key, value in serializer.validated_data.items():
                setattr(profile, key, value)
            profile.save()

