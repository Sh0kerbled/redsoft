from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class AuthTests(APITestCase):
    def setUp(self):
        cache.clear()  # reset throttle counters between tests
        User.objects.create_user(username="alice", email="alice@example.com", password="S3cure-pass!")

    def test_register_creates_user(self):
        r = self.client.post(
            "/accounts/register/",
            {"username": "bob", "email": "Bob@Example.com", "password": "An0ther-pass!"},
            format="json",
        )
        self.assertEqual(r.status_code, 201)
        self.assertTrue(User.objects.filter(username="bob", email="bob@example.com").exists())

    def test_register_rejects_duplicate_email(self):
        r = self.client.post(
            "/accounts/register/",
            {"username": "alice2", "email": "ALICE@example.com", "password": "An0ther-pass!"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.assertIn("email", r.data)

    def test_register_rejects_weak_password(self):
        r = self.client.post(
            "/accounts/register/",
            {"username": "carol", "email": "carol@example.com", "password": "12345678"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)

    def test_login_returns_tokens_and_me_works(self):
        r = self.client.post(
            "/accounts/login/", {"email": "alice@example.com", "password": "S3cure-pass!"}, format="json"
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["user"]["username"], "alice")

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        me = self.client.get("/accounts/me/")
        self.assertEqual(me.data["email"], "alice@example.com")

        refreshed = self.client.post("/accounts/token/refresh/", {"refresh": r.data["refresh"]}, format="json")
        self.assertEqual(refreshed.status_code, 200)
        self.assertIn("access", refreshed.data)

    def test_login_same_error_for_unknown_email_and_bad_password(self):
        unknown = self.client.post("/accounts/login/", {"email": "nobody@example.com", "password": "x"}, format="json")
        wrong = self.client.post("/accounts/login/", {"email": "alice@example.com", "password": "x"}, format="json")
        self.assertEqual(unknown.status_code, 400)
        self.assertEqual(unknown.data, wrong.data)

    def test_logout_revokes_refresh_token(self):
        r = self.client.post(
            "/accounts/login/", {"email": "alice@example.com", "password": "S3cure-pass!"}, format="json"
        )
        refresh = r.data["refresh"]
        self.assertEqual(self.client.post("/accounts/logout/", {"refresh": refresh}, format="json").status_code, 205)
        again = self.client.post("/accounts/token/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(again.status_code, 401)


FAST_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # keeps the throttle loops quick


@override_settings(PASSWORD_HASHERS=FAST_HASHERS)
class LoginThrottleTests(APITestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user(username="alice", email="alice@example.com", password="S3cure-pass!")

    def login(self, email, **extra):
        return self.client.post("/accounts/login/", {"email": email, "password": "wrong"}, format="json", **extra)

    def test_rotating_x_forwarded_for_does_not_bypass_ip_limit(self):
        # Different email every time so only the per-IP limit (20/min) can trip.
        codes = [self.login(f"user{i}@example.com", HTTP_X_FORWARDED_FOR=f"10.1.{i}.{i}").status_code for i in range(21)]
        self.assertEqual(codes[:20], [400] * 20)
        self.assertEqual(codes[20], 429)

    def test_forwarded_header_is_honoured_only_when_proxies_are_trusted(self):
        # NUM_PROXIES=1 (TRUST_X_FORWARDED_FOR on): the last hop is the client key.
        rest = {**settings.REST_FRAMEWORK, "NUM_PROXIES": 1}
        with override_settings(REST_FRAMEWORK=rest):
            for i in range(20):
                self.login(f"a{i}@example.com", HTTP_X_FORWARDED_FOR="9.9.9.9")
            self.assertEqual(self.login("b@example.com", HTTP_X_FORWARDED_FOR="9.9.9.9").status_code, 429)
            self.assertEqual(self.login("c@example.com", HTTP_X_FORWARDED_FOR="8.8.8.8").status_code, 400)

    def test_default_num_proxies_is_zero(self):
        self.assertEqual(settings.REST_FRAMEWORK["NUM_PROXIES"], 0)

    def test_per_email_limit_applies_across_ips_and_ignores_case(self):
        variants = ["alice@example.com", "ALICE@example.com", " Alice@Example.com "]
        codes = [self.login(variants[i % 3], HTTP_X_FORWARDED_FOR=f"10.2.0.{i}").status_code for i in range(11)]
        self.assertEqual(codes[:10], [400] * 10)
        self.assertEqual(codes[10], 429)
        # another account is unaffected
        self.assertEqual(self.login("someone-else@example.com").status_code, 400)


class LoginTimingTests(APITestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user(username="alice", email="alice@example.com", password="S3cure-pass!")

    def test_unknown_email_still_runs_a_password_hash(self):
        with mock.patch("accounts.views.make_password") as hasher:
            r = self.client.post("/accounts/login/", {"email": "nobody@example.com", "password": "x"}, format="json")
        self.assertEqual(r.status_code, 400)
        hasher.assert_called_once_with("x")

    def test_known_email_does_not_take_the_dummy_path(self):
        with mock.patch("accounts.views.make_password") as hasher:
            self.client.post("/accounts/login/", {"email": "alice@example.com", "password": "x"}, format="json")
        hasher.assert_not_called()


class RefreshWithDeletedUserTests(APITestCase):
    def test_refresh_token_of_deleted_user_is_401_not_500(self):
        user = User.objects.create_user(username="ghost", email="ghost@example.com", password="S3cure-pass!")
        refresh = str(RefreshToken.for_user(user))
        user.delete()
        r = self.client.post("/accounts/token/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(r.status_code, 401)

    def test_refresh_token_of_deactivated_user_is_401(self):
        user = User.objects.create_user(username="off", email="off@example.com", password="S3cure-pass!")
        refresh = str(RefreshToken.for_user(user))
        User.objects.filter(pk=user.pk).update(is_active=False)
        self.assertEqual(self.client.post("/accounts/token/refresh/", {"refresh": refresh}, format="json").status_code, 401)


class EmailUniquenessConstraintTests(TestCase):
    def test_db_rejects_emails_differing_only_by_case(self):
        User.objects.create_user(username="u1", email="Same@Example.com", password="S3cure-pass!")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(username="u2", email="same@example.com", password="S3cure-pass!")

    def test_blank_emails_may_repeat(self):
        User.objects.create_user(username="b1", email="", password="S3cure-pass!")
        User.objects.create_user(username="b2", email="", password="S3cure-pass!")
        self.assertEqual(User.objects.filter(email="").count(), 2)
