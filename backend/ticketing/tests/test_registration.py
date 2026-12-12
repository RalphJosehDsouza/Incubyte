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

    def test_registration_rejects_requested_admin_privileges(self):
        for flag in ("is_staff", "is_superuser"):
            with self.subTest(flag=flag):
                username = f"buyer_{flag}"
                payload = {
                    "username": username,
                    "password": "Example-passphrase-42",
                    flag: True,
                }

                response = self.client.post("/api/auth/register", payload, format="json")

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertFalse(get_user_model().objects.filter(username=username).exists())
