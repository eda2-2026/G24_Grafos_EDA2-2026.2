from secrets import token_urlsafe
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import AccessToken

from users.authentication import CookieJWTAuthentication

User = get_user_model()
TEST_PASSWORD = token_urlsafe(18)


class CookieJWTAuthenticationTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.authenticator = CookieJWTAuthentication()
        self.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpass"
        )
        self.token = str(AccessToken.for_user(self.user))

    def test_authenticate_with_cookie(self):
        request = self.factory.get("/")
        request.COOKIES["access_token"] = self.token

        with patch.object(CookieJWTAuthentication, "get_validated_token", return_value=self.token):
            with patch.object(CookieJWTAuthentication, "get_user", return_value=self.user):
                user, validated_token = self.authenticator.authenticate(request)

                assert user == self.user
                assert validated_token == self.token

    def test_authenticate_with_header(self):
        request = self.factory.get("/")
        request.META["HTTP_AUTHORIZATION"] = f"Bearer {self.token}"

        with patch.object(CookieJWTAuthentication, "get_validated_token", return_value=self.token):
            with patch.object(CookieJWTAuthentication, "get_user", return_value=self.user):
                user, validated_token = self.authenticator.authenticate(request)

                assert user == self.user
                assert validated_token == self.token

    def test_authenticate_without_token(self):
        request = self.factory.get("/")
        assert self.authenticator.authenticate(request) is None

    def test_authenticate_invalid_token(self):
        request = self.factory.get("/")
        request.COOKIES["access_token"] = "invalid.token.value"

        with patch.object(
            CookieJWTAuthentication,
            "get_validated_token",
            side_effect=AuthenticationFailed("Token inválido"),
        ):
            with pytest.raises(AuthenticationFailed):
                self.authenticator.authenticate(request)

    def test_authenticate_with_malformed_header(self):
        request = self.factory.get("/")
        request.META["HTTP_AUTHORIZATION"] = self.token

        with patch.object(
            CookieJWTAuthentication,
            "get_validated_token",
            side_effect=AuthenticationFailed("Token inválido"),
        ):
            with pytest.raises(AuthenticationFailed):
                self.authenticator.authenticate(request)


@override_settings(
    TEST_USER_LOGIN_ENABLED=True,
    TEST_USER_USERNAME="professor_teste",
    TEST_USER_EMAIL="professor@example.test",
    TEST_USER_PASSWORD=TEST_PASSWORD,
    FRONTEND_URL="http://localhost:5173",
)
class ProfessorLoginTests(TestCase):
    def setUp(self):
        self.url = reverse("test_user_login")
        call_command("seed_test_user", verbosity=0)

    def test_seed_is_idempotent_and_creates_a_regular_user(self):
        user = User.objects.get(username="professor_teste")
        call_command("seed_test_user", verbosity=0)
        self.assertEqual(User.objects.count(), 1)
        self.assertTrue(user.check_password(TEST_PASSWORD))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_login_accepts_seeded_credentials_and_authenticates_api(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.get(self.url).status_code, 200)
        response = client.post(
            self.url,
            {
                "username": "professor_teste",
                "password": TEST_PASSWORD,
                "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
            },
        )
        self.assertRedirects(
            response, "http://localhost:5173/#/found", fetch_redirect_response=False
        )
        self.assertTrue(response.cookies["access_token"]["httponly"])
        self.assertEqual(client.get(reverse("user-validate")).status_code, 200)

    def test_invalid_credentials_do_not_create_session(self):
        response = self.client.post(
            self.url, {"username": "professor_teste", "password": "errada"}
        )
        self.assertEqual(response.status_code, 401)
        self.assertNotIn("access_token", response.cookies)

    @override_settings(TEST_USER_LOGIN_ENABLED=False)
    def test_access_is_disabled_when_not_enabled(self):
        self.assertEqual(self.client.get(self.url).status_code, 404)
