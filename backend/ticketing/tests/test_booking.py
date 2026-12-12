from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import IntegrityError, connections
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from ticketing.models import Event


def create_event(seats):
    return Event.objects.create(
        code="JAZZ", name="Jazz Night", venue="Bandra Hall", category="concert",
        starts_at=timezone.now() + timedelta(days=1), ticket_price_paise=12550,
        available_seats=seats,
    )


class BookingTests(APITestCase):
    def setUp(self):
        self.event = create_event(2)
        self.url = f"/api/events/{self.event.pk}/book"
        self.buyer = get_user_model().objects.create_user(username="buyer")
        self.client.force_authenticate(user=self.buyer)

    def test_exact_remaining_quantity_uses_authenticated_buyer_and_event_price(self):
        response = self.client.post(self.url, {"tickets": 2, "user": 999, "total_price": "0"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["total_price"], "251.00")
        booking = apps.get_model("ticketing", "Booking").objects.get(pk=response.data["id"])
        self.assertEqual((booking.user_id, booking.event_id), (self.buyer.pk, self.event.pk))
        self.assertEqual((booking.tickets, booking.status), (2, "confirmed"))
        self.assertTrue(timezone.is_aware(booking.booked_at))
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 0)
        Event.objects.filter(pk=self.event.pk).update(ticket_price_paise=90000)
        booking.refresh_from_db()
        self.assertEqual((booking.unit_price_paise, booking.total_price_paise), (12550, 25100))

    def test_invalid_quantities_and_overbooking_preserve_inventory(self):
        for payload in [{}, {"tickets": None}, {"tickets": True}, {"tickets": "2"},
                        {"tickets": 0}, {"tickets": -1}, {"tickets": 1.5}]:
            with self.subTest(payload=payload):
                self.assertEqual(self.client.post(self.url, payload, format="json").status_code, 400)
        self.assertEqual(self.client.post(self.url, {"tickets": 3}, format="json").status_code, 409)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 2)
        self.assertFalse(apps.get_model("ticketing", "Booking").objects.exists())

    def test_event_at_or_after_start_cannot_be_booked(self):
        for now in [self.event.starts_at, self.event.starts_at + timedelta(seconds=1)]:
            with self.subTest(now=now), patch("django.utils.timezone.now", return_value=now):
                self.assertEqual(self.client.post(self.url, {"tickets": 1}, format="json").status_code, 409)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 2)

    def test_visitor_and_missing_event(self):
        self.assertEqual(APIClient().post(self.url, {"tickets": 1}, format="json").status_code, 401)
        missing = f"/api/events/{self.event.pk + 1}/book"
        self.assertEqual(self.client.post(missing, {"tickets": 1}, format="json").status_code, 404)

    def test_booked_event_cannot_be_deleted_or_rescheduled(self):
        self.assertEqual(self.client.post(self.url, {"tickets": 1}, format="json").status_code, 201)
        admin = get_user_model().objects.create_user(username="staff", is_staff=True)
        self.client.force_authenticate(user=admin)
        detail = f"/api/events/{self.event.pk}"
        payload = {"code": "JAZZ", "name": "Updated", "venue": "Hall", "category": "concert",
                   "ticket_price": "150", "starts_at": self.event.starts_at.isoformat()}
        self.assertEqual(self.client.put(detail, payload, format="json").status_code, 200)
        payload["starts_at"] = (self.event.starts_at + timedelta(days=1)).isoformat()
        self.assertEqual(self.client.put(detail, payload, format="json").status_code, 409)
        self.assertEqual(self.client.delete(detail).status_code, 409)
        self.assertTrue(Event.objects.filter(pk=self.event.pk, starts_at=self.event.starts_at).exists())

    def test_record_failure_rolls_back_reserved_seats(self):
        booking_model = apps.get_model("ticketing", "Booking")
        with patch.object(booking_model.objects, "create", side_effect=IntegrityError("simulated failure")):
            with self.assertRaises(IntegrityError):
                self.client.post(self.url, {"tickets": 1}, format="json")
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_seats, 2)
        self.assertFalse(booking_model.objects.exists())


class BookingConcurrencyTests(TransactionTestCase):
    def test_two_buyers_compete_for_one_seat(self):
        event = create_event(1)
        buyers = [get_user_model().objects.create_user(username=name) for name in ("first", "second")]
        start = Barrier(2)

        def book(user):
            try:
                client = APIClient()
                client.force_authenticate(user=user)
                start.wait(timeout=10)
                return client.post(f"/api/events/{event.pk}/book", {"tickets": 1}, format="json").status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as workers:
            self.assertCountEqual(workers.map(book, buyers), [201, 409])
        event.refresh_from_db()
        self.assertEqual(event.available_seats, 0)
        self.assertEqual(apps.get_model("ticketing", "Booking").objects.count(), 1)
