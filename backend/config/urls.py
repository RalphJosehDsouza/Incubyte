from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView

from ticketing.views import RegistrationView

urlpatterns = [
    path("api/auth/login", TokenObtainPairView.as_view(), name="login"),
    path("api/auth/register", RegistrationView.as_view(), name="register"),
]
