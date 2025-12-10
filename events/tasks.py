from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from .models import Event, RSVP


@shared_task
def send_event_created_email(event_id, organizer_email, organizer_name):
    """Send email notification when an event is created"""
    try:
        event = Event.objects.get(id=event_id)
        subject = f'Event "{event.title}" Created Successfully'
        message = f'''
Hello {organizer_name},

Your event "{event.title}" has been created successfully!

Event Details:
- Title: {event.title}
- Location: {event.location}
- Start Time: {event.start_time}
- End Time: {event.end_time}
- Public: {'Yes' if event.is_public else 'No'}

You can manage your event at: http://localhost:8000/api/events/{event.id}/

Best regards,
Event Management System
        '''
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL or 'noreply@eventsystem.com',
            [organizer_email],
            fail_silently=False,
        )
        return f'Email sent to {organizer_email}'
    except Event.DoesNotExist:
        return f'Event with id {event_id} does not exist'


@shared_task
def send_rsvp_notification_email(event_id, user_email, user_name, rsvp_status):
    """Send email notification when someone RSVPs to an event"""
    try:
        event = Event.objects.get(id=event_id)
        subject = f'RSVP Update for "{event.title}"'
        message = f'''
Hello {user_name},

Thank you for updating your RSVP status to "{rsvp_status}" for the event:

Event: {event.title}
Location: {event.location}
Start Time: {event.start_time}

We look forward to seeing you there!

Best regards,
Event Management System
        '''
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL or 'noreply@eventsystem.com',
            [user_email],
            fail_silently=False,
        )
        
        # Also notify the organizer
        if event.organizer.email:
            organizer_subject = f'New RSVP for "{event.title}"'
            organizer_message = f'''
Hello {event.organizer.username},

{user_name} has RSVP'd "{rsvp_status}" to your event "{event.title}".

Best regards,
Event Management System
            '''
            send_mail(
                organizer_subject,
                organizer_message,
                settings.DEFAULT_FROM_EMAIL or 'noreply@eventsystem.com',
                [event.organizer.email],
                fail_silently=False,
            )
        
        return f'RSVP notification sent to {user_email}'
    except Event.DoesNotExist:
        return f'Event with id {event_id} does not exist'

