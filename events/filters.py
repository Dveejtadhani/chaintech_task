import django_filters
from .models import Event


class EventFilter(django_filters.FilterSet):
    """Filter for Event model"""
    title = django_filters.CharFilter(lookup_expr='icontains')
    location = django_filters.CharFilter(lookup_expr='icontains')
    organizer__username = django_filters.CharFilter(lookup_expr='icontains')
    is_public = django_filters.BooleanFilter()
    start_time__gte = django_filters.DateTimeFilter(field_name='start_time', lookup_expr='gte')
    start_time__lte = django_filters.DateTimeFilter(field_name='start_time', lookup_expr='lte')

    class Meta:
        model = Event
        fields = ['title', 'location', 'organizer__username', 'is_public', 'start_time']

