from django.contrib.auth.models import User
from django.test import override_settings
from rest_framework.test import APITestCase
from accounts.models import EmailVerificationToken, UserProfile


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AccountsApiTests(APITestCase):
    def setUp(self):
        self.strong_password = "TestUser@123"

    def test_register_verify_login_profile_logout_flow(self):
        reg = self.client.post(
            "/api/auth/register/",
            {"username": "ali_test", "email": "ali@example.com", "password": self.strong_password},
            format="json",
        )
        self.assertEqual(reg.status_code, 201)
        self.assertTrue(reg.data["success"])

        user = User.objects.get(username="ali_test")
        profile = UserProfile.objects.get(user=user)
        self.assertFalse(profile.email_verified)

        # Unverified users cannot log in
        blocked = self.client.post(
            "/api/auth/login/",
            {"email": "ali@example.com", "password": self.strong_password},
            format="json",
        )
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(blocked.data["error"], "email_not_verified")

        # Verify email using generated token
        ev = EmailVerificationToken.objects.get(user=user)
        verify = self.client.get(f"/api/auth/verify-email/{ev.token}/")
        self.assertEqual(verify.status_code, 200)
        profile.refresh_from_db()
        self.assertTrue(profile.email_verified)

        # Login succeeds and returns token
        login = self.client.post(
            "/api/auth/login/",
            {"email": "ali@example.com", "password": self.strong_password},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        token = login.data["token"]

        # Profile requires auth, then works with token
        self.assertEqual(self.client.get("/api/auth/profile/").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        prof = self.client.get("/api/auth/profile/")
        self.assertEqual(prof.status_code, 200)
        self.assertEqual(prof.data["email"], "ali@example.com")

        # Logout deletes token
        logout = self.client.post("/api/auth/logout/")
        self.assertEqual(logout.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/profile/").status_code, 401)

    def test_register_rejects_weak_password_and_duplicate_email(self):
        weak = self.client.post(
            "/api/auth/register/",
            {"username": "weakuser", "email": "weak@example.com", "password": "abc"},
            format="json",
        )
        self.assertEqual(weak.status_code, 400)
        self.assertEqual(weak.data["error"], "weak_password")

        User.objects.create_user(username="dup1", email="dup@example.com", password=self.strong_password)
        dup = self.client.post(
            "/api/auth/register/",
            {"username": "dup2", "email": "dup@example.com", "password": self.strong_password},
            format="json",
        )
        self.assertEqual(dup.status_code, 400)
        self.assertEqual(dup.data["error"], "email_exists")

    def test_login_invalid_credentials_returns_401(self):
        user = User.objects.create_user(username="bob_test", email="bob@example.com", password=self.strong_password)
        user.profile.email_verified = True
        user.profile.save()

        res = self.client.post(
            "/api/auth/login/",
            {"email": "bob@example.com", "password": "WrongPassword@1"},
            format="json",
        )
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.data["error"], "invalid_credentials")
