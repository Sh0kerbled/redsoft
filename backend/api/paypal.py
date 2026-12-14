"""Thin client for the PayPal REST API (subscriptions + webhook verification).

Nothing here runs unless settings.PAYPAL_ENABLED is true; the views check that
first and answer 503 otherwise.
"""

import threading
import time

import requests
from django.conf import settings

BASE_URLS = {
    "sandbox": "https://api-m.sandbox.paypal.com",
    "live": "https://api-m.paypal.com",
}
TIMEOUT = (5, 20)  # connect, read seconds

_session = requests.Session()
_token = {"value": None, "expires_at": 0.0}
_token_lock = threading.Lock()


class PayPalDisabled(RuntimeError):
    pass


def _base_url():
    return BASE_URLS.get(settings.PAYPAL_MODE, BASE_URLS["sandbox"])


def plan_ids():
    """Map of our plan name -> PayPal plan id."""
    return {
        "pro": settings.PAYPAL_PRO_PLAN_ID,
        "ultimate": settings.PAYPAL_ULTIMATE_PLAN_ID,
    }


def get_access_token():
    if not settings.PAYPAL_ENABLED:
        raise PayPalDisabled("PayPal is not configured")
    # PayPal tokens live ~9 hours; reuse one until a minute before expiry
    # instead of requesting a fresh token on every API call.
    with _token_lock:
        if _token["value"] and time.monotonic() < _token["expires_at"]:
            return _token["value"]
        r = _session.post(
            f"{_base_url()}/v1/oauth2/token",
            auth=(settings.PAYPAL_CLIENT_ID, settings.PAYPAL_CLIENT_SECRET),
            data={"grant_type": "client_credentials"},
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        data = r.json()
        _token["value"] = data["access_token"]
        _token["expires_at"] = time.monotonic() + int(data.get("expires_in", 3600)) - 60
        return _token["value"]


def _request(method, path, **kwargs):
    r = _session.request(
        method,
        f"{_base_url()}{path}",
        headers={"Authorization": f"Bearer {get_access_token()}"},
        timeout=TIMEOUT,
        **kwargs,
    )
    r.raise_for_status()
    return r.json() if r.content else {}


def create_subscription(plan_id, user, return_url, cancel_url):
    return _request(
        "POST",
        "/v1/billing/subscriptions",
        json={
            "plan_id": plan_id,
            # Lets activation check that the subscription belongs to this user.
            "custom_id": str(user.pk),
            "subscriber": {"email_address": user.email},
            "application_context": {
                "return_url": return_url,
                "cancel_url": cancel_url,
                "user_action": "SUBSCRIBE_NOW",
                "shipping_preference": "NO_SHIPPING",
            },
        },
    )


def get_subscription(subscription_id):
    return _request("GET", f"/v1/billing/subscriptions/{subscription_id}")


def cancel_subscription(subscription_id, reason="User cancelled"):
    _request(
        "POST",
        f"/v1/billing/subscriptions/{subscription_id}/cancel",
        json={"reason": reason},
    )


def verify_webhook(request):
    """Ask PayPal whether a webhook delivery is genuine."""
    if not settings.PAYPAL_WEBHOOK_ID:
        return False
    headers = request.headers
    result = _request(
        "POST",
        "/v1/notifications/verify-webhook-signature",
        json={
            "auth_algo": headers.get("PAYPAL-AUTH-ALGO"),
            "cert_url": headers.get("PAYPAL-CERT-URL"),
            "transmission_id": headers.get("PAYPAL-TRANSMISSION-ID"),
            "transmission_sig": headers.get("PAYPAL-TRANSMISSION-SIG"),
            "transmission_time": headers.get("PAYPAL-TRANSMISSION-TIME"),
            "webhook_id": settings.PAYPAL_WEBHOOK_ID,
            "webhook_event": request.data,
        },
    )
    return result.get("verification_status") == "SUCCESS"
