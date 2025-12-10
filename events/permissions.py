from rest_framework import permissions


class IsOrganizerOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow organizers of an event to edit or delete it.
    For creating events, authentication is required.
    """

    def has_permission(self, request, view):
        # Allow read-only access to anyone
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Require authentication for write operations (POST, PUT, PATCH, DELETE)
        if not request.user or not request.user.is_authenticated:
            return False
        
        return True

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to the organizer of the event
        return obj.organizer == request.user


class CanViewPrivateEvent(permissions.BasePermission):
    """
    Custom permission to check if a user can view a private event.
    Private events are only visible to the organizer and users who have RSVP'd.
    """

    def has_object_permission(self, request, view, obj):
        from .models import RSVP
        # Public events are visible to everyone
        if obj.is_public:
            return True

        # Private events are only visible to organizer or users who RSVP'd
        if request.user.is_authenticated:
            if obj.organizer == request.user:
                return True
            # Check if user has RSVP'd to this event
            return RSVP.objects.filter(event=obj, user=request.user).exists()

        # Unauthenticated users cannot view private events
        return False


class CanRSVP(permissions.BasePermission):
    """
    Permission to check if user can RSVP to an event.
    Users can RSVP if the event is public or they are invited.
    For now, we'll allow RSVP if event is public or user can view it.
    """

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return True

    def has_object_permission(self, request, view, obj):
        from .models import RSVP
        # Public events: anyone can RSVP
        if obj.is_public:
            return True

        # Private events: only organizer can view, but we'll allow RSVP for now
        # In a real app, you might want to check invitations here
        return True

