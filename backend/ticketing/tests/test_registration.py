from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase


class RegistrationTests(APITestCase):
    def test_visitor_can_register_an_ordinary_account(self):
        credentials = {"username": "ticketbuyer", "password": "Example-passphrase-42"}

        response = self.client.post("/api/auth/register", credentials, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = get_user_model().objects.get(username=credentials["username"])
        self.assertTrue(user.check_password(credentials["password"]))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
