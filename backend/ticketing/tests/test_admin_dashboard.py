from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from ticketing.models import Event


class AdminDashboardTests(APITestCase):
    def test_login_token_reflects_staff_membership_from_database(self):
        for username, staff in [("organiser", True), ("buyer", False)]:
            with self.subTest(username=username):
                get_user_model().objects.create_user(username=username, password="local-example", is_staff=staff)
                response = self.client.post("/api/auth/login", {
                    "username": username, "password": "local-example", "is_staff": True,
                }, format="json")
                self.assertEqual(response.status_code, 200)
                self.assertIs(AccessToken(response.data["access"]).get("is_staff"), staff)

    def test_only_staff_can_request_inventory_including_past_events(self):
        Event.objects.create(code="PAST", name="Past show", venue="Hall", category="concert",
                             starts_at=timezone.now() - timedelta(days=1), ticket_price_paise=100, available_seats=2)
        for username, staff, expected in [("staff", True, 200), ("buyer", False, 403)]:
            with self.subTest(username=username):
                self.client.force_authenticate(user=get_user_model().objects.create_user(username=username, is_staff=staff))
                response = self.client.get("/api/events", {"scope": "all"})
                self.assertEqual(response.status_code, expected)
                if staff:
                    self.assertEqual([event["code"] for event in response.data], ["PAST"])
