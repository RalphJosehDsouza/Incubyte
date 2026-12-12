from django.db import transaction
from django.utils import timezone
from rest_framework.generics import CreateAPIView, ListAPIView, ListCreateAPIView, UpdateAPIView
from rest_framework.permissions import SAFE_METHODS, AllowAny, IsAdminUser, IsAuthenticated

from .models import Event
from .serializers import EventSearchSerializer, EventSerializer, EventUpdateSerializer, RegistrationSerializer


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
        params = EventSearchSerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        lookups = {
            "name": "name__icontains",
            "venue": "venue__icontains",
            "category": "category__iexact",
            "date_from": "starts_at__date__gte",
            "date_to": "starts_at__date__lte",
            "min_price": "ticket_price_paise__gte",
            "max_price": "ticket_price_paise__lte",
        }
        filters = {lookups[key]: value for key, value in params.validated_data.items() if value != ""}
        return upcoming_events().filter(**filters)


class EventDetailView(UpdateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = EventUpdateSerializer
    queryset = Event.objects.all()
    http_method_names = ["put", "options"]

    @transaction.atomic
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)
