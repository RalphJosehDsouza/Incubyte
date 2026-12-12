from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView

from ticketing.views import EventDetailView, EventListCreateView, EventSearchView, RegistrationView

urlpatterns = [
    path("api/events", EventListCreateView.as_view(), name="event-list"),
    path("api/events/search", EventSearchView.as_view(), name="event-search"),
    path("api/events/<int:pk>", EventDetailView.as_view(), name="event-detail"),
    path("api/auth/login", TokenObtainPairView.as_view(), name="login"),
    path("api/auth/register", RegistrationView.as_view(), name="register"),
]
