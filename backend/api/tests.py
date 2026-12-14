from unittest import mock

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from .models import Subscription

User = get_user_model()

PAYPAL_ON = dict(
    PAYPAL_ENABLED=True,
    PAYPAL_PRO_PLAN_ID="P-PRO",
    PAYPAL_ULTIMATE_PLAN_ID="P-ULT",
)


@override_settings(PAYPAL_ENABLED=False)
class PaymentsDisabledTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="alice", email="alice@example.com", password="pw")
        self.client.force_authenticate(self.user)

    def test_config_reports_disabled(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/payments/config/").data, {"enabled": False})

    @mock.patch("api.paypal._session")
    def test_payment_endpoints_return_503_without_calling_paypal(self, session):
        for url in ("create-subscription", "activate-subscription", "cancel-subscription", "webhook"):
            r = self.client.post(f"/payments/{url}/", {"plan": "pro"}, format="json")
            self.assertEqual(r.status_code, 503, url)
            self.assertEqual(r.data["code"], "payments_disabled")
        session.request.assert_not_called()
        session.post.assert_not_called()

    def test_my_subscription_still_works(self):
        self.assertEqual(self.client.get("/payments/my-subscription/").data, {"plan": "basic", "status": "free"})
        Subscription.objects.create(user=self.user, plan="pro", paypal_subscription_id="I-1")
        self.assertEqual(self.client.get("/payments/my-subscription/").data, {"plan": "pro", "status": "active"})

    def test_requires_auth(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/payments/my-subscription/").status_code, 401)


@override_settings(**PAYPAL_ON)
class ActivateSubscriptionTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="alice", email="alice@example.com", password="pw")
        self.client.force_authenticate(self.user)

    def activate(self, paypal_data):
        with mock.patch("api.paypal.get_subscription", return_value=paypal_data):
            return self.client.post("/payments/activate-subscription/", {"subscription_id": "I-1"}, format="json")

    def test_plan_comes_from_paypal(self):
        r = self.activate({"status": "ACTIVE", "custom_id": str(self.user.pk), "plan_id": "P-ULT"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Subscription.objects.get(user=self.user).plan, "ultimate")

    def test_rejects_other_users_subscription(self):
        r = self.activate({"status": "ACTIVE", "custom_id": "999", "plan_id": "P-PRO"})
        self.assertEqual(r.status_code, 403)
        self.assertFalse(Subscription.objects.exists())
