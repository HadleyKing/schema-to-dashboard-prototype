from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken


class AccountApiTests(APITestCase):
    def setUp(self):
        self.password = "a-secure-test-password"
        self.user = get_user_model().objects.create_user(
            username="tester", email="tester@example.com", password=self.password
        )

    def test_login_and_current_user(self):
        response = self.client.post(
            reverse("accounts:token"),
            {"username": self.user.username, "password": self.password},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"]["username"], self.user.username)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        current_user = self.client.get(reverse("accounts:me"))
        self.assertEqual(current_user.status_code, status.HTTP_200_OK)
        self.assertEqual(current_user.data["email"], self.user.email)

    def test_current_user_requires_authentication(self):
        response = self.client.get(reverse("accounts:me"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_blacklists_refresh_token(self):
        refresh = RefreshToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

        response = self.client.post(reverse("accounts:logout"), {"refresh": str(refresh)})
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        second_response = self.client.post(
            reverse("accounts:logout"), {"refresh": str(refresh)}
        )
        self.assertEqual(second_response.status_code, status.HTTP_400_BAD_REQUEST)
