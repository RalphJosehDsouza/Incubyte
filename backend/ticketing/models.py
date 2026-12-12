from django.db import models


class Event(models.Model):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=200)
    venue = models.CharField(max_length=200)
    category = models.CharField(max_length=80)
    starts_at = models.DateTimeField()
    ticket_price_paise = models.PositiveBigIntegerField()
    available_seats = models.PositiveIntegerField()
