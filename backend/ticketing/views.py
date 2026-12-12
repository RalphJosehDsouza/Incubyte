from django.db import connection, transaction
from django.db.models import F, Sum
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import CreateAPIView, GenericAPIView, ListAPIView, ListCreateAPIView, UpdateAPIView
from rest_framework.mixins import DestroyModelMixin
from rest_framework.response import Response
from rest_framework.permissions import SAFE_METHODS, AllowAny, IsAdminUser, IsAuthenticated

from .models import Booking, Event
from .serializers import (
    BookingSerializer, Conflict, EventSearchSerializer, EventSerializer,
    EventUpdateSerializer, RegistrationSerializer,
)


def upcoming_events():
    return Event.objects.filter(starts_at__gt=timezone.now()).order_by("starts_at", "id")


class RegistrationView(CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = RegistrationSerializer


class EventListCreateView(ListCreateAPIView):
    serializer_class = EventSerializer

    def get_permissions(self):
        if self.request.method in SAFE_METHODS and self.request.query_params.get("scope") != "all":
            return [IsAuthenticated()]
        return [IsAdminUser()]

    def get_queryset(self):
        if self.request.query_params.get("scope") == "all":
            return Event.objects.order_by("starts_at", "id")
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


class EventDetailView(DestroyModelMixin, UpdateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = EventUpdateSerializer
    queryset = Event.objects.all()
    http_method_names = ["put", "delete", "options"]

    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        try:
            return self.destroy(request, *args, **kwargs)
        except ProtectedError as error:
            raise Conflict({"event": "An event with booking history cannot be deleted."}) from error

    @transaction.atomic
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)


class AddSeatsView(GenericAPIView):
    permission_classes = [IsAdminUser]
    queryset = Event.objects.all()
    serializer_class = EventSerializer

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        event = self.get_object()
        seats = request.data.get("seats") if isinstance(request.data, dict) else None
        if type(seats) is not int or seats < 1:
            raise ValidationError({"seats": "Enter a positive whole number of seats."})

        field = Event._meta.get_field("available_seats")
        _, max_seats = connection.ops.integer_field_range(field.get_internal_type())
        reserved = event.bookings.filter(status=Booking.Status.CONFIRMED).aggregate(
            tickets=Sum("tickets", default=0)
        )["tickets"]
        if seats > max_seats - event.available_seats - reserved:
            raise ValidationError({"seats": "The resulting inventory exceeds the maximum seat count."})

        Event.objects.filter(pk=event.pk).update(available_seats=F("available_seats") + seats)
        event.refresh_from_db()
        return Response(self.get_serializer(event).data)


class BookTicketsView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    queryset = Event.objects.all()
    serializer_class = BookingSerializer

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        event = self.get_object()
        tickets = request.data.get("tickets") if isinstance(request.data, dict) else None
        if type(tickets) is not int or tickets < 1:
            raise ValidationError({"tickets": "Enter a positive whole number of tickets."})

        now = timezone.now()
        if event.starts_at <= now:
            raise Conflict({"event": "This event has already started."})
        if tickets > event.available_seats:
            raise Conflict({"tickets": "There are not enough available seats."})
        total = tickets * event.ticket_price_paise
        _, max_total = connection.ops.integer_field_range("PositiveBigIntegerField")
        if total > max_total:
            raise ValidationError({"tickets": "The booking total exceeds the maximum supported amount."})

        reserved = Event.objects.filter(pk=event.pk, starts_at__gt=now, available_seats__gte=tickets).update(
            available_seats=F("available_seats") - tickets
        )
        if not reserved:
            raise Conflict({"tickets": "These seats are no longer available."})
        booking = Booking.objects.create(
            user=request.user, event=event, tickets=tickets,
            unit_price_paise=event.ticket_price_paise, total_price_paise=total,
        )
        return Response(self.get_serializer(booking).data, status=status.HTTP_201_CREATED)


class MyBookingsView(ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).select_related("event").order_by("-booked_at", "-pk")


class CancelBookingView(GenericAPIView):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).select_related("event")

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        booking = self.get_object()
        changed = self.get_queryset().filter(
            pk=booking.pk, status=Booking.Status.CONFIRMED, event__starts_at__gt=timezone.now()
        ).update(status=Booking.Status.CANCELLED)
        if not changed:
            if booking.status == Booking.Status.CANCELLED:
                raise Conflict({"status": "This booking has already been cancelled."})
            raise Conflict({"event": "This event has already started."})
        Event.objects.filter(pk=booking.event_id).update(available_seats=F("available_seats") + booking.tickets)
        booking.status = Booking.Status.CANCELLED
        return Response(self.get_serializer(booking).data)
