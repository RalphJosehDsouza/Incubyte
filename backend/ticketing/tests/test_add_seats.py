from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from ticketing.models import Event


class AddSeatsTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_user(username="organiser", is_staff=True)
        cls.buyer = get_user_model().objects.create_user(username="buyer")
        cls.event = Event.objects.create(
            code="JAZZ", name="Jazz Night", venue="Bandra Hall", category="concert",
            starts_at=timezone.now() + timedelta(days=2), ticket_price_paise=12550,
            available_seats=0,
        )
        cls.url = f"/api/events/{cls.event.pk}/add-seats"

    def test_staff_can_reopen_a_sold_out_event_and_increment_existing_stock(self):
        self.client.force_authenticate(user=self.admin)
        for seats, expected in [(3, 3), (2, 5)]:
            response = self.client.post(self.url, {"seats": seats}, format="json")
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data["available_seats"], expected)
            self.event.refresh_from_db()
            self.assertEqual(self.event.available_seats, expected)

    def test_invalid_quantities_leave_inventory_unchanged(self):
        self.client.force_authenticate(user=self.admin)
        for payload in [{}, {"seats": None}, {"seats": 0}, {"seats": -1}, {"seats": 1.5},
                        {"seats": True}, {"seats": "2"}, {"seats": 10**25}]:
            with self.subTest(payload=payload):
                response = self.client.post(self.url, payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("seats", response.data)
                self.event.refresh_from_db()
                self.assertEqual(self.event.available_seats, 0)

    def test_visitor_and_ordinary_user_cannot_add_seats(self):
        for user, expected in [(None, status.HTTP_401_UNAUTHORIZED), (self.buyer, status.HTTP_403_FORBIDDEN)]:
            with self.subTest(expected=expected):
                if user is not None:
                    self.client.force_authenticate(user=user)
                response = self.client.post(self.url, {"seats": 2}, format="json")
                self.assertEqual(response.status_code, expected)
                self.event.refresh_from_db()
                self.assertEqual(self.event.available_seats, 0)

    def test_missing_event_returns_not_found(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(f"/api/events/{self.event.pk + 1}/add-seats", {"seats": 2}, format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
