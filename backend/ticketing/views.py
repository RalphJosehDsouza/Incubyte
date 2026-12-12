from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny, IsAdminUser

from .serializers import EventSerializer, RegistrationSerializer


class RegistrationView(CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = RegistrationSerializer


class EventCreateView(CreateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = EventSerializer
