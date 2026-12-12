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


class EventSearchFilterTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username="browser")
        start = (timezone.now() + timedelta(days=7)).replace(hour=0, minute=0, second=0, microsecond=0)
        cls.day = start.date().isoformat()
        for code, category, offset, paise in [
            ("BEFORE", "concert", timedelta(seconds=-1), 1000),
            ("FREE", "concert", timedelta(), 0),
            ("OTHER", "concert-film", timedelta(hours=12), 1000),
            ("LAST", "concert", timedelta(days=1, microseconds=-1), 12550),
            ("AFTER", "concert", timedelta(days=1), 12551),
        ]:
            Event.objects.create(
                code=code, name=code, venue="Bandra Hall", category=category,
                starts_at=start + offset, ticket_price_paise=paise, available_seats=5,
            )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

    def assert_results(self, filters, codes):
        response = self.client.get("/api/events/search", filters)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([event["code"] for event in response.data], codes)

    def test_category_and_inclusive_date_and_price_ranges_combine(self):
        self.assert_results(
            {"category": "CONCERT", "date_from": self.day, "date_to": self.day,
             "min_price": "0", "max_price": "125.50"},
            ["FREE", "LAST"],
        )

    def test_single_bounds_and_empty_results(self):
        for filters, codes in [
            ({"date_from": self.day}, ["FREE", "OTHER", "LAST", "AFTER"]),
            ({"date_to": self.day}, ["BEFORE", "FREE", "OTHER", "LAST"]),
            ({"max_price": "0"}, ["FREE"]),
            ({"min_price": "125.50"}, ["LAST", "AFTER"]),
            ({"max_price": "125.50"}, ["BEFORE", "FREE", "OTHER", "LAST"]),
            ({"min_price": "125.52"}, []),
        ]:
            with self.subTest(filters=filters):
                self.assert_results(filters, codes)

    def test_invalid_ranges_return_bad_request(self):
        for filters in [
            {"date_from": "2030-01-02", "date_to": "2030-01-01"},
            {"min_price": "2", "max_price": "1"},
            {"date_from": "2030-02-30"},
            {"max_price": "free"},
        ]:
            with self.subTest(filters=filters):
                response = self.client.get("/api/events/search", filters)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
