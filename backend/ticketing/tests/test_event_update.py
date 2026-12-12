from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from ticketing.models import Event


class EventUpdateTests(APITestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user(username="organiser", is_staff=True)
        self.event = Event.objects.create(
            code="MUM-TECH", name="Tech Meetup", venue="Main Hall", category="conference",
            starts_at=timezone.now() + timedelta(days=7), ticket_price_paise=10000,
            available_seats=20,
        )
        self.url = f"/api/events/{self.event.pk}"
        self.payload = {
            "code": " mum-tech ", "name": "Tech Workshop", "venue": "Bandra Hall",
            "category": "workshop", "starts_at": self.event.starts_at.isoformat(),
            "ticket_price": "125.50",
        }

    def test_staff_can_edit_details_and_price_while_keeping_the_event_code(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.put(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.event.refresh_from_db()
        self.assertEqual(self.event.code, "MUM-TECH")
        for field in ("name", "venue", "category"):
            self.assertEqual(getattr(self.event, field), self.payload[field])
        self.assertEqual(self.event.ticket_price_paise, 12550)
        self.assertEqual(self.event.available_seats, 20)

    def test_ordinary_user_cannot_edit_an_event(self):
        buyer = get_user_model().objects.create_user(username="buyer")
        self.client.force_authenticate(user=buyer)
        original = Event.objects.values().get()
        response = self.client.put(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Event.objects.values().get(), original)

    def test_duplicate_code_preserves_both_events(self):
        Event.objects.create(
            code="JAZZ", name="Jazz Night", venue="Auditorium", category="concert",
            starts_at=self.event.starts_at, ticket_price_paise=15000, available_seats=50,
        )
        self.client.force_authenticate(user=self.admin)
        events = Event.objects.order_by("pk").values()
        originals = list(events)
        response = self.client.put(self.url, {**self.payload, "code": " jazz "}, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("code", response.data)
        self.assertEqual(list(events.all()), originals)

    def test_detail_edit_cannot_overwrite_available_seats(self):
        self.client.force_authenticate(user=self.admin)
        original = Event.objects.values().get()
        response = self.client.put(self.url, {**self.payload, "available_seats": 200}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Event.objects.values().get(), original)
