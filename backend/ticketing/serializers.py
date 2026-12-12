from django.contrib.auth import get_user_model
from rest_framework import serializers


class RegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ["id", "username", "password"]
        extra_kwargs = {"password": {"write_only": True, "trim_whitespace": False}}

    def create(self, validated_data):
        return get_user_model().objects.create_user(**validated_data)
