from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Event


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


class EventSerializer(serializers.ModelSerializer):
    ticket_price = RupeePriceField(
        source="ticket_price_paise", max_digits=12, decimal_places=2, min_value=0
    )

    class Meta:
        model = Event
        fields = ["id", "code", "name", "venue", "category", "starts_at", "ticket_price", "available_seats"]
