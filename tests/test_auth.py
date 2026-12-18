"""Registration, cookie authentication and session revocation tests."""
from unittest.mock import patch

from django.contrib import admin
from django.db import IntegrityError
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.test import APITestCase

from apps.auth_app.api.serializers import RegistrationSerializer
from apps.auth_app.models import AuthSession, User
from apps.auth_app.services import issue_tokens, revoke_session

from .fixtures import PASSWORD, create_user, registration_data

FAST_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@override_settings(PASSWORD_HASHERS=FAST_HASHERS)
class RegistrationTests(APITestCase):
    """Check registration data, password hashing and duplicate handling."""

    def register(self, data):
        """Submit a registration request."""
        return self.client.post(reverse("register"), data, format="json")

    def test_registration(self):
        """Create an account without disclosing its password."""
        response = self.register(registration_data())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            response.data, {"detail": "User created successfully!"},
        )
        user = User.objects.get(username="quizowner")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotEqual(user.password, PASSWORD)
        self.assertEqual(str(user), "quizowner")

    def test_duplicate_accounts(self):
        """Reject duplicate usernames and case-insensitive duplicate emails."""
        create_user()
        self.assertEqual(self.register(registration_data()).status_code, 400)
        data = registration_data("different")
        data["email"] = "QUIZOWNER@EXAMPLE.COM"
        self.assertEqual(self.register(data).status_code, 400)

    def test_invalid_registration_fields(self):
        """Reject invalid usernames, email addresses and passwords."""
        cases = [
            {"username": "bad username"}, {"email": "not-an-email"},
            {"confirmed_password": "Different9!"}, {"password": "short"},
            {"password": "abc", "confirmed_password": "abc"},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                response = self.register(registration_data() | changes)
                self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_password_similarity(self):
        """Reject a password that is too similar to its username."""
        data = registration_data("QuizOwner9")
        data.update(password="QuizOwner9", confirmed_password="QuizOwner9")
        response = self.register(data)
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)

    def test_uniqueness_race(self):
        """Translate database uniqueness conflicts into validation errors."""
        serializer = RegistrationSerializer(data=registration_data())
        self.assertTrue(serializer.is_valid())
        with patch.object(
            User.objects, "create_user", side_effect=IntegrityError,
        ):
            with self.assertRaises(ValidationError):
                serializer.save()
        self.assertFalse(User.objects.exists())


@override_settings(PASSWORD_HASHERS=FAST_HASHERS, COOKIE_SECURE=False)
class AuthenticationTests(APITestCase):
    """Exercise all authentication endpoints and replay protection."""

    def setUp(self):
        """Create the test account."""
        self.user = create_user()

    def login(self, **overrides):
        """Authenticate with the normal JSON login contract."""
        data = {"username": self.user.username, "password": PASSWORD}
        data.update(overrides)
        return self.client.post(reverse("login"), data, format="json")

    def refresh(self):
        """Refresh access using the cookie jar."""
        return self.client.post(reverse("token-refresh"), {}, format="json")

    def logout(self):
        """Log out the current session."""
        return self.client.post(reverse("logout"), {}, format="json")

    def quiz_list_status(self):
        """Return the status of an authenticated quiz list request."""
        return self.client.get(reverse("quiz-list")).status_code

    def test_login_cookies(self):
        """Require HTTP-only cookies and the documented user response."""
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["id"], self.user.pk)
        self.assertEqual(set(response.data), {"detail", "user"})
        for name in ("access_token", "refresh_token"):
            cookie = response.cookies[name]
            self.assertTrue(cookie["httponly"])
            self.assertEqual(cookie["path"], "/api/")
            self.assertEqual(cookie["samesite"], "Lax")

    def test_invalid_credentials(self):
        """Return the same error for wrong and unknown credentials."""
        wrong = self.login(password="incorrect")
        missing = self.login(username="unknown")
        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(wrong.data, missing.data)
        response = self.client.post(reverse("login"), {})
        self.assertEqual(response.status_code, 401)

    def test_missing_and_invalid_tokens(self):
        """Reject absent and malformed cookie credentials."""
        self.assertEqual(self.quiz_list_status(), 401)
        self.assertEqual(self.refresh().status_code, 401)
        self.assertEqual(self.logout().status_code, 401)
        self.client.cookies["refresh_token"] = "invalid"
        self.assertEqual(self.refresh().status_code, 401)
        self.client.cookies["access_token"] = "invalid"
        self.assertEqual(self.quiz_list_status(), 401)

    def test_refresh(self):
        """Issue access through a refresh cookie without an access cookie."""
        self.login()
        del self.client.cookies["access_token"]
        response = self.refresh()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cookies["access_token"]["httponly"])
        self.assertEqual(response.data, {"detail": "Token refreshed"})
        self.assertEqual(self.quiz_list_status(), 200)

    def test_logout_revokes_all_access_tokens(self):
        """Reject replay of initial and refreshed tokens after logout."""
        self.login()
        original = self.client.cookies["access_token"].value
        refresh = self.client.cookies["refresh_token"].value
        self.refresh()
        renewed = self.client.cookies["access_token"].value
        response = self.logout()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.cookies["access_token"]["max-age"], 0)
        self.assertEqual(response.cookies["refresh_token"]["max-age"], 0)
        self.assert_revoked_access(original, renewed)
        self.client.cookies["refresh_token"] = refresh
        self.assertEqual(self.refresh().status_code, 401)

    def assert_revoked_access(self, *tokens):
        """Verify that every previously issued access token is rejected."""
        for token in tokens:
            self.client.cookies["access_token"] = token
            self.assertEqual(self.quiz_list_status(), 401)

    def test_logout_with_malformed_refresh(self):
        """Revoke valid access even if the supplied refresh is malformed."""
        self.login()
        self.client.cookies["refresh_token"] = "invalid"
        self.assertEqual(self.logout().status_code, 200)
        self.assertTrue(AuthSession.objects.get(user=self.user).revoked)

    def test_session_isolation(self):
        """Revoke one session without revoking a separate login."""
        access, _ = issue_tokens(self.user)
        other_access, other_refresh = issue_tokens(self.user)
        revoke_session(access, str(other_refresh))
        self.client.cookies["access_token"] = str(other_access)
        self.assertEqual(self.quiz_list_status(), 200)
        self.client.cookies["refresh_token"] = str(other_refresh)
        self.assertEqual(self.refresh().status_code, 200)

    def test_admin_session_model(self):
        """Expose a readable session and forbid manual session creation."""
        issue_tokens(self.user)
        session = AuthSession.objects.get(user=self.user)
        self.assertEqual(str(session), str(session.pk))
        session_admin = admin.site._registry[AuthSession]
        self.assertFalse(session_admin.has_add_permission(None))

    @override_settings(FRONTEND_ORIGINS=["http://127.0.0.1:5500"])
    def test_origin_policy(self):
        """Allow the configured origin and reject unsafe browser requests."""
        url = reverse("login")
        data = {"username": self.user.username, "password": PASSWORD}
        for headers in ({"HTTP_ORIGIN": "https://foreign.example"},
                        {"HTTP_SEC_FETCH_SITE": "cross-site"}):
            response = self.client.post(url, data, **headers)
            self.assertEqual(response.status_code, 403)
        response = self.client.post(
            url, data, HTTP_ORIGIN="http://127.0.0.1:5500",
        )
        self.assertEqual(response.status_code, 200)
