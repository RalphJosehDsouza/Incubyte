from django.utils import timezone
from rest_framework.generics import CreateAPIView, ListAPIView, ListCreateAPIView
from rest_framework.permissions import SAFE_METHODS, AllowAny, IsAdminUser, IsAuthenticated

from .models import Event
from .serializers import EventSerializer, RegistrationSerializer


def upcoming_events():
    return Event.objects.filter(starts_at__gt=timezone.now()).order_by("starts_at", "id")


class RegistrationView(CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = RegistrationSerializer


class EventListCreateView(ListCreateAPIView):
    serializer_class = EventSerializer

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [IsAuthenticated()]
        return [IsAdminUser()]

    def get_queryset(self):
        return upcoming_events()


class EventSearchView(ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = EventSerializer

    def get_queryset(self):
        events = upcoming_events()
        params = self.request.query_params
        name = params.get("name", "").strip()
        venue = params.get("venue", "").strip()
        if name:
            events = events.filter(name__icontains=name)
        if venue:
            events = events.filter(venue__icontains=venue)
        return events
