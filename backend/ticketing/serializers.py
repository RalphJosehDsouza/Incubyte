from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers, status
from rest_framework.exceptions import APIException
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Booking, Event


class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["is_staff"] = user.is_staff
        return token


class RegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ["id", "username", "password"]
        extra_kwargs = {"password": {"write_only": True, "trim_whitespace": False}}

    def validate(self, attrs):
        errors = {
            field: "This field cannot be set during registration."
            for field in ("is_staff", "is_superuser")
            if field in self.initial_data
        }
        if errors:
            raise serializers.ValidationError(errors)
        return super().validate(attrs)

    def create(self, validated_data):
        return get_user_model().objects.create_user(**validated_data)


class RupeePriceField(serializers.DecimalField):
    def to_internal_value(self, data):
        rupees = super().to_internal_value(data)
        return int(rupees * 100)

    def to_representation(self, value):
        return super().to_representation(Decimal(value) / 100)


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT


class DuplicateEventCode(Conflict):
    default_code = "duplicate_event_code"
    default_detail = {"code": "An event with this code already exists."}


class EventSearchSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_blank=True)
    venue = serializers.CharField(required=False, allow_blank=True)
    category = serializers.CharField(required=False, allow_blank=True)
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    min_price = RupeePriceField(required=False, max_digits=12, decimal_places=2, min_value=0)
    max_price = RupeePriceField(required=False, max_digits=12, decimal_places=2, min_value=0)

    def validate(self, attrs):
        for lower, upper in (("date_from", "date_to"), ("min_price", "max_price")):
            if lower in attrs and upper in attrs and attrs[upper] < attrs[lower]:
                raise serializers.ValidationError({upper: f"Must be greater than or equal to {lower}."})
        return attrs


class EventSerializer(serializers.ModelSerializer):
    ticket_price = RupeePriceField(
        source="ticket_price_paise", max_digits=12, decimal_places=2, min_value=0
    )

    class Meta:
        model = Event
        fields = ["id", "code", "name", "venue", "category", "starts_at", "ticket_price", "available_seats"]
        extra_kwargs = {"code": {"validators": []}}

    def validate_code(self, value):
        code = value.strip().upper()
        if len(code) > self.fields["code"].max_length:
            raise serializers.ValidationError("Uppercase event code exceeds the maximum length.")
        return code

    @transaction.atomic
    def create(self, validated_data):
        # The configured SQLite IMMEDIATE transaction serializes the lookup and insert.
        if Event.objects.filter(code__iexact=validated_data["code"]).exists():
            raise DuplicateEventCode()
        return super().create(validated_data)


class EventUpdateSerializer(EventSerializer):
    class Meta(EventSerializer.Meta):
        read_only_fields = ["available_seats"]

    def validate(self, attrs):
        if attrs["starts_at"] != self.instance.starts_at and self.instance.bookings.exists():
            raise Conflict({"starts_at": "An event with booking history cannot be rescheduled."})
        if "available_seats" in self.initial_data:
            raise serializers.ValidationError({"available_seats": "Seat inventory cannot be edited here."})
        conflicts = Event.objects.filter(code__iexact=attrs["code"]).exclude(pk=self.instance.pk)
        if conflicts.exists():
            raise DuplicateEventCode()
        return attrs


class BookingSerializer(serializers.ModelSerializer):
    event_name = serializers.CharField(source="event.name", read_only=True)
    starts_at = serializers.DateTimeField(source="event.starts_at", read_only=True)
    unit_price = RupeePriceField(source="unit_price_paise", max_digits=19, decimal_places=2, read_only=True)
    total_price = RupeePriceField(source="total_price_paise", max_digits=19, decimal_places=2, read_only=True)

    class Meta:
        model = Booking
        fields = ["id", "user", "event", "event_name", "starts_at", "tickets",
                  "unit_price", "total_price", "booked_at", "status"]
        read_only_fields = fields
