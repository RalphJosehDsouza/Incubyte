from django.conf import settings
from django.db import models


class Event(models.Model):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=200)
    venue = models.CharField(max_length=200)
    category = models.CharField(max_length=80)
    starts_at = models.DateTimeField()
    ticket_price_paise = models.PositiveBigIntegerField()
    available_seats = models.PositiveIntegerField()


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed"
        CANCELLED = "cancelled"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    event = models.ForeignKey(Event, on_delete=models.PROTECT, related_name="bookings")
    tickets = models.PositiveBigIntegerField()
    unit_price_paise = models.PositiveBigIntegerField()
    total_price_paise = models.PositiveBigIntegerField()
    booked_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status, default=Status.CONFIRMED)
