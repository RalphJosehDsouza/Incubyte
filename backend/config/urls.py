from django.urls import path

from ticketing.views import RegistrationView

urlpatterns = [
    path("api/auth/register", RegistrationView.as_view(), name="register"),
]
