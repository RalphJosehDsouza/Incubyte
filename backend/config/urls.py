from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView

from ticketing.views import (
    AddSeatsView, BookTicketsView, CancelBookingView, EventDetailView, EventListCreateView,
    EventSearchView, MyBookingsView, RegistrationView,
)

urlpatterns = [
    path("api/events", EventListCreateView.as_view(), name="event-list"),
    path("api/events/search", EventSearchView.as_view(), name="event-search"),
    path("api/events/<int:pk>", EventDetailView.as_view(), name="event-detail"),
    path("api/events/<int:pk>/add-seats", AddSeatsView.as_view(), name="event-add-seats"),
    path("api/events/<int:pk>/book", BookTicketsView.as_view(), name="event-book"),
    path("api/bookings/me", MyBookingsView.as_view(), name="my-bookings"),
    path("api/bookings/<int:pk>/cancel", CancelBookingView.as_view(), name="booking-cancel"),
    path("api/auth/login", TokenObtainPairView.as_view(), name="login"),
    path("api/auth/register", RegistrationView.as_view(), name="register"),
]
