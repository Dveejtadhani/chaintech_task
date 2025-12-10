from django.http import JsonResponse
from django.urls import reverse


def api_root(request):
    """
    API root endpoint that lists all available endpoints
    """
    return JsonResponse({
        'message': 'Event Management System API',
        'version': '1.0',
        'endpoints': {
            'authentication': {
                'obtain_token': request.build_absolute_uri(reverse('token_obtain_pair')),
                'refresh_token': request.build_absolute_uri(reverse('token_refresh')),
            },
            'events': {
                'list': request.build_absolute_uri('/api/events/'),
                'create': request.build_absolute_uri('/api/events/'),
                'detail': request.build_absolute_uri('/api/events/{id}/'),
                'rsvp': request.build_absolute_uri('/api/events/{event_id}/rsvp/'),
                'update_rsvp': request.build_absolute_uri('/api/events/{event_id}/rsvp/{user_id}/'),
                'reviews': request.build_absolute_uri('/api/events/{event_id}/reviews/'),
            },
            'rsvps': {
                'list': request.build_absolute_uri('/api/rsvps/'),
            },
            'reviews': {
                'list': request.build_absolute_uri('/api/reviews/'),
            },
            'profiles': {
                'list': request.build_absolute_uri('/api/profiles/'),
            },
            'admin': request.build_absolute_uri(reverse('admin:index')),
        },
        'documentation': 'See README.md for detailed API documentation',
    })

