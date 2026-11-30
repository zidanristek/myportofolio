from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from main.models import Experience


class TokenAuthTest(APITestCase):
    """The flow the Flutter app follows: log in, post with the token, log out."""

    def setUp(self):
        self.owner = User.objects.create_superuser(
            username="owner", password="test-password", email="owner@example.com",
        )
        self.visitor = User.objects.create_user(username="visitor", password="test-password")
        self.login_url = reverse("api:auth-login")
        self.logout_url = reverse("api:auth-logout")
        self.list_url = reverse("api:experience-list")
        self.payload = {
            "title": "Asisten Dosen PBP", "description": "Membantu lab Flutter.",
            "category": "part-time", "thumbnail": "", "is_finished": False,
        }

    def login(self, username="owner", password="test-password"):
        return self.client.post(
            self.login_url, {"username": username, "password": password}, format="json",
        )

    def test_login_returns_a_token_for_valid_credentials(self):
        response = self.login()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["token"], Token.objects.get(user=self.owner).key)
        self.assertEqual(response.data["username"], "owner")
        self.assertTrue(response.data["is_superuser"])

    def test_login_reuses_the_same_token(self):
        self.assertEqual(self.login().data["token"], self.login().data["token"])

    def test_wrong_password_gets_no_token(self):
        response = self.login(password="wrong")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Token.objects.exists())

    def test_create_without_token_is_401(self):
        response = self.client.post(self.list_url, self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response["WWW-Authenticate"], "Token")

    def test_create_with_unknown_token_is_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token not-a-real-key")
        response = self.client.post(self.list_url, self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_owner_token_creates_an_ongoing_experience(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.login().data['token']}")
        response = self.client.post(self.list_url, self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Experience.objects.get(pk=response.data["id"])
        self.assertEqual(created.title, "Asisten Dosen PBP")
        self.assertTrue(created.is_ongoing)

    def test_visitor_token_is_known_but_forbidden(self):
        token = self.login(username="visitor").data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        response = self.client.post(self.list_url, self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_read_stays_public_without_a_token(self):
        self.assertEqual(self.client.get(self.list_url).status_code, status.HTTP_200_OK)

    def test_logout_revokes_the_token(self):
        token = self.login().data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        self.assertEqual(self.client.post(self.logout_url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Token.objects.filter(key=token).exists())
        response = self.client.post(self.list_url, self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
