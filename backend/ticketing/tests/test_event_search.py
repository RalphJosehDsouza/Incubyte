from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from ticketing.models import Event


class EventSearchTests(APITestCase):
    def test_search_matches_both_name_and_venue_for_upcoming_events(self):
        user = get_user_model().objects.create_user(username="attendee")
        self.client.force_authenticate(user=user)
        now = timezone.now()
        for code, name, venue, days in [
            ("MATCH", "Mumbai Jazz Night", "Bandra Hall", 1),
            ("NAME-ONLY", "Mumbai Jazz Night", "Fort Theatre", 1),
            ("VENUE-ONLY", "Comedy Night", "Bandra Hall", 1),
            ("PAST", "Mumbai Jazz Night", "Bandra Hall", -1),
        ]:
            Event.objects.create(
                code=code,
                name=name,
                venue=venue,
                category="performance",
                starts_at=now + timedelta(days=days),
                ticket_price_paise=12550,
                available_seats=20,
            )

        response = self.client.get("/api/events/search", {"name": "JAZZ", "venue": "bandra"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([event["code"] for event in response.data], ["MATCH"])
