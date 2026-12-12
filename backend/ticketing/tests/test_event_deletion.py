from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from ticketing.models import Event


class EventDeletionTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_user(username="organiser", is_staff=True)
        cls.buyer = get_user_model().objects.create_user(username="buyer")
        for code in ("DELETE", "KEEP"):
            Event.objects.create(
                code=code, name=code, venue="Bandra Hall", category="conference",
                starts_at=timezone.now() + timedelta(days=7), ticket_price_paise=10000,
                available_seats=20,
            )
        cls.url = f"/api/events/{Event.objects.get(code='DELETE').pk}"

    def test_staff_can_delete_only_the_selected_unbooked_event(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.content, b"")
        self.assertEqual(list(Event.objects.values_list("code", flat=True)), ["KEEP"])

    def test_ordinary_user_cannot_delete_an_event(self):
        self.client.force_authenticate(user=self.buyer)
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertCountEqual(Event.objects.values_list("code", flat=True), ["DELETE", "KEEP"])

    def test_deleting_an_unknown_event_returns_not_found(self):
        self.client.force_authenticate(user=self.admin)
        missing_id = Event.objects.latest("pk").pk + 1
        response = self.client.delete(f"/api/events/{missing_id}")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertCountEqual(Event.objects.values_list("code", flat=True), ["DELETE", "KEEP"])
