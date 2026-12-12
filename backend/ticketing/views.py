from django.utils import timezone
from rest_framework.generics import CreateAPIView, ListCreateAPIView
from rest_framework.permissions import SAFE_METHODS, AllowAny, IsAdminUser, IsAuthenticated

from .models import Event
from .serializers import EventSerializer, RegistrationSerializer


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
        return Event.objects.filter(starts_at__gt=timezone.now()).order_by("starts_at", "id")
