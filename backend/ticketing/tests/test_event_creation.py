from datetime import timedelta

from django.apps import apps
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase


class EventCreationTests(APITestCase):
    def setUp(self):
        self.start = (timezone.now() + timedelta(days=7)).replace(microsecond=0)
        self.payload = {
            "code": "MUM-TECH",
            "name": "Mumbai Tech Meetup",
            "venue": "Bandra Hall",
            "category": "conference",
            "starts_at": self.start.isoformat(),
            "ticket_price": "125.50",
            "available_seats": 20,
        }

    def test_staff_member_can_create_an_event(self):
        admin = get_user_model().objects.create_user(username="organiser", is_staff=True)
        self.client.force_authenticate(user=admin)
        response = self.client.post("/api/events", self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        event = apps.get_model("ticketing", "Event").objects.get()
        self.assertEqual(event.pk, response.data["id"])
        for field in ("code", "name", "venue", "category", "available_seats"):
            with self.subTest(field=field):
                self.assertEqual(getattr(event, field), self.payload[field])
        self.assertEqual(event.starts_at, self.start)
        self.assertEqual(event.ticket_price_paise, 12550)

    def test_ordinary_user_cannot_create_an_event(self):
        user = get_user_model().objects.create_user(username="buyer")
        self.client.force_authenticate(user=user)
        response = self.client.post("/api/events", self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(apps.get_model("ticketing", "Event").objects.exists())

    def test_visitor_must_sign_in_to_create_an_event(self):
        response = self.client.post("/api/events", self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(apps.get_model("ticketing", "Event").objects.exists())

    def test_duplicate_codes_return_a_conflict_and_preserve_the_original_event(self):
        admin = get_user_model().objects.create_user(username="organiser", is_staff=True)
        self.client.force_authenticate(user=admin)
        created = self.client.post("/api/events", self.payload, format="json")
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        events = apps.get_model("ticketing", "Event").objects
        original = events.values().get()

        for code in ("MUM-TECH", " mum-tech "):
            with self.subTest(code=code):
                duplicate = {**self.payload, "code": code, "name": "Another meetup"}
                response = self.client.post("/api/events", duplicate, format="json")

                self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
                self.assertIn("code", response.data)
                self.assertEqual(list(events.values()), [original])
