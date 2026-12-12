from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView

from ticketing.views import AddSeatsView, BookTicketsView, EventDetailView, EventListCreateView, EventSearchView, RegistrationView

urlpatterns = [
    path("api/events", EventListCreateView.as_view(), name="event-list"),
    path("api/events/search", EventSearchView.as_view(), name="event-search"),
    path("api/events/<int:pk>", EventDetailView.as_view(), name="event-detail"),
    path("api/events/<int:pk>/add-seats", AddSeatsView.as_view(), name="event-add-seats"),
    path("api/events/<int:pk>/book", BookTicketsView.as_view(), name="event-book"),
    path("api/auth/login", TokenObtainPairView.as_view(), name="login"),
    path("api/auth/register", RegistrationView.as_view(), name="register"),
]
