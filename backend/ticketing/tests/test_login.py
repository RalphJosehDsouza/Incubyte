from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken


class LoginTests(APITestCase):
    def test_valid_credentials_return_an_access_token_for_the_user(self):
        credentials = {"username": "ticketbuyer", "password": "Example-passphrase-42"}
        user = get_user_model().objects.create_user(**credentials)

        response = self.client.post("/api/auth/login", credentials, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        token = AccessToken(response.data["access"])
        self.assertEqual(str(token["user_id"]), str(user.pk))

    def test_wrong_password_returns_no_tokens(self):
        get_user_model().objects.create_user(username="buyer", password="correct-password")
        response = self.client.post(
            "/api/auth/login", {"username": "buyer", "password": "wrong-password"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)
