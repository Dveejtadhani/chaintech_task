from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from datetime import datetime, timedelta
from .models import Event, RSVP, Review, UserProfile


class EventAPITestCase(TestCase):
    """Test cases for Event API endpoints"""

    def setUp(self):
        """Set up test data"""
        self.client = APIClient()
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='test1@example.com',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpass123'
        )
        self.user_profile1 = UserProfile.objects.create(
            user=self.user1,
            full_name='Test User 1',
            bio='Test bio',
            location='Test Location'
        )
        
        self.public_event = Event.objects.create(
            title='Public Event',
            description='A public event',
            organizer=self.user1,
            location='Test Location',
            start_time=datetime.now() + timedelta(days=1),
            end_time=datetime.now() + timedelta(days=1, hours=2),
            is_public=True
        )
        
        self.private_event = Event.objects.create(
            title='Private Event',
            description='A private event',
            organizer=self.user1,
            location='Test Location',
            start_time=datetime.now() + timedelta(days=2),
            end_time=datetime.now() + timedelta(days=2, hours=2),
            is_public=False
        )

    def test_create_event_authenticated(self):
        """Test creating an event when authenticated"""
        self.client.force_authenticate(user=self.user1)
        url = reverse('event-list')
        data = {
            'title': 'New Event',
            'description': 'Test description',
            'location': 'Test Location',
            'start_time': (datetime.now() + timedelta(days=1)).isoformat(),
            'end_time': (datetime.now() + timedelta(days=1, hours=2)).isoformat(),
            'is_public': True
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Event.objects.count(), 3)

    def test_create_event_unauthenticated(self):
        """Test that unauthenticated users cannot create events"""
        url = reverse('event-list')
        data = {
            'title': 'New Event',
            'description': 'Test description',
            'location': 'Test Location',
            'start_time': (datetime.now() + timedelta(days=1)).isoformat(),
            'end_time': (datetime.now() + timedelta(days=1, hours=2)).isoformat(),
            'is_public': True
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_public_events(self):
        """Test listing public events"""
        url = reverse('event-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)  # Only public event

    def test_get_event_detail(self):
        """Test getting event details"""
        url = reverse('event-detail', kwargs={'pk': self.public_event.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Public Event')

    def test_update_event_as_organizer(self):
        """Test updating event as organizer"""
        self.client.force_authenticate(user=self.user1)
        url = reverse('event-detail', kwargs={'pk': self.public_event.pk})
        data = {'title': 'Updated Title'}
        response = self.client.patch(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.public_event.refresh_from_db()
        self.assertEqual(self.public_event.title, 'Updated Title')

    def test_update_event_as_non_organizer(self):
        """Test that non-organizers cannot update events"""
        self.client.force_authenticate(user=self.user2)
        url = reverse('event-detail', kwargs={'pk': self.public_event.pk})
        data = {'title': 'Unauthorized Update'}
        response = self.client.patch(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_event_as_organizer(self):
        """Test deleting event as organizer"""
        self.client.force_authenticate(user=self.user1)
        url = reverse('event-detail', kwargs={'pk': self.public_event.pk})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Event.objects.count(), 1)

    def test_view_private_event_without_permission(self):
        """Test that users cannot view private events without RSVP"""
        self.client.force_authenticate(user=self.user2)
        url = reverse('event-detail', kwargs={'pk': self.private_event.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_view_private_event_with_rsvp(self):
        """Test that users can view private events after RSVP"""
        self.client.force_authenticate(user=self.user2)
        RSVP.objects.create(event=self.private_event, user=self.user2, status='Going')
        url = reverse('event-detail', kwargs={'pk': self.private_event.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class RSVPAPITestCase(TestCase):
    """Test cases for RSVP API endpoints"""

    def setUp(self):
        """Set up test data"""
        self.client = APIClient()
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='test1@example.com',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpass123'
        )
        self.event = Event.objects.create(
            title='Test Event',
            description='Test description',
            organizer=self.user1,
            location='Test Location',
            start_time=datetime.now() + timedelta(days=1),
            end_time=datetime.now() + timedelta(days=1, hours=2),
            is_public=True
        )

    def test_create_rsvp(self):
        """Test creating an RSVP"""
        self.client.force_authenticate(user=self.user2)
        url = reverse('event-rsvp', kwargs={'pk': self.event.pk})
        data = {'status': 'Going'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(RSVP.objects.count(), 1)
        self.assertEqual(RSVP.objects.first().status, 'Going')

    def test_update_rsvp_status(self):
        """Test updating RSVP status"""
        self.client.force_authenticate(user=self.user2)
        rsvp = RSVP.objects.create(event=self.event, user=self.user2, status='Maybe')
        url = reverse('event-update-rsvp', kwargs={'pk': self.event.pk, 'user_id': self.user2.pk})
        data = {'status': 'Going'}
        response = self.client.patch(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        rsvp.refresh_from_db()
        self.assertEqual(rsvp.status, 'Going')

    def test_rsvp_unauthenticated(self):
        """Test that unauthenticated users cannot RSVP"""
        url = reverse('event-rsvp', kwargs={'pk': self.event.pk})
        data = {'status': 'Going'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ReviewAPITestCase(TestCase):
    """Test cases for Review API endpoints"""

    def setUp(self):
        """Set up test data"""
        self.client = APIClient()
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='test1@example.com',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpass123'
        )
        self.event = Event.objects.create(
            title='Test Event',
            description='Test description',
            organizer=self.user1,
            location='Test Location',
            start_time=datetime.now() + timedelta(days=1),
            end_time=datetime.now() + timedelta(days=1, hours=2),
            is_public=True
        )

    def test_create_review(self):
        """Test creating a review"""
        self.client.force_authenticate(user=self.user2)
        url = reverse('event-reviews', kwargs={'pk': self.event.pk})
        data = {
            'rating': 5,
            'comment': 'Great event!'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Review.objects.count(), 1)

    def test_list_reviews(self):
        """Test listing reviews for an event"""
        Review.objects.create(
            event=self.event,
            user=self.user2,
            rating=5,
            comment='Great event!'
        )
        # Use the action URL for listing reviews
        url = reverse('event-reviews', kwargs={'pk': self.event.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_duplicate_review(self):
        """Test that users cannot review the same event twice"""
        self.client.force_authenticate(user=self.user2)
        Review.objects.create(
            event=self.event,
            user=self.user2,
            rating=5,
            comment='Great event!'
        )
        url = reverse('event-reviews', kwargs={'pk': self.event.pk})
        data = {
            'rating': 4,
            'comment': 'Another review'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_rating(self):
        """Test that rating must be between 1 and 5"""
        self.client.force_authenticate(user=self.user2)
        url = reverse('event-reviews', kwargs={'pk': self.event.pk})
        data = {
            'rating': 6,
            'comment': 'Invalid rating'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class FilteringAndSearchTestCase(TestCase):
    """Test cases for filtering and search functionality"""

    def setUp(self):
        """Set up test data"""
        self.client = APIClient()
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='test1@example.com',
            password='testpass123'
        )
        self.event1 = Event.objects.create(
            title='Django Workshop',
            description='Learn Django',
            organizer=self.user1,
            location='New York',
            start_time=datetime.now() + timedelta(days=1),
            end_time=datetime.now() + timedelta(days=1, hours=2),
            is_public=True
        )
        self.event2 = Event.objects.create(
            title='Python Conference',
            description='Python talks',
            organizer=self.user1,
            location='San Francisco',
            start_time=datetime.now() + timedelta(days=2),
            end_time=datetime.now() + timedelta(days=2, hours=2),
            is_public=True
        )

    def test_search_events(self):
        """Test searching events by title"""
        url = reverse('event-list')
        response = self.client.get(url, {'search': 'Django'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['title'], 'Django Workshop')

    def test_filter_by_location(self):
        """Test filtering events by location"""
        url = reverse('event-list')
        response = self.client.get(url, {'location': 'New York'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['location'], 'New York')

    def test_filter_by_is_public(self):
        """Test filtering events by public status"""
        url = reverse('event-list')
        response = self.client.get(url, {'is_public': 'true'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)

