from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APITestCase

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
