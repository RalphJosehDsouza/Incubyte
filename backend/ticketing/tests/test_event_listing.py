from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from ticketing.models import Event


class EventListingTests(APITestCase):
    def test_visitor_must_sign_in_to_list_events(self):
        response = self.client.get("/api/events")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_sees_only_upcoming_events_in_start_time_then_id_order(self):
        user = get_user_model().objects.create_user(username="attendee")
        self.client.force_authenticate(user=user)
        now = datetime(2027, 1, 10, 12, tzinfo=timezone.utc)
        for code, offset, seats in [
            ("LATE", 60, 12),
            ("PAST", -1, 10),
            ("STARTING", 0, 10),
            ("SOLD-OUT", 1, 0),
            ("SAME-TIME", 1, 5),
        ]:
            Event.objects.create(
                code=code,
                name=code,
                venue="Bandra Hall",
                category="conference",
                starts_at=now + timedelta(seconds=offset),
                ticket_price_paise=12550,
                available_seats=seats,
            )

        with patch("django.utils.timezone.now", return_value=now):
            response = self.client.get("/api/events")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [event["code"] for event in response.data],
            ["SOLD-OUT", "SAME-TIME", "LATE"],
        )
