import functools
import logging

import requests
from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from . import paypal
from .models import Subscription

logger = logging.getLogger(__name__)

PAYMENTS_DISABLED = {"error": "Онлайн-оплата временно недоступна.", "code": "payments_disabled"}


def requires_paypal(view):
    """Answer 503 instead of calling PayPal when it is not configured."""

    @functools.wraps(view)
    def wrapper(request, *args, **kwargs):
        if not settings.PAYPAL_ENABLED:
            return Response(PAYMENTS_DISABLED, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        try:
            return view(request, *args, **kwargs)
        except requests.RequestException:
            logger.exception("PayPal request failed")
            return Response(
                {"error": "Платёжный сервис недоступен, попробуйте позже."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

    return wrapper


@api_view(["GET"])
@permission_classes([AllowAny])
def payments_config(request):
    return Response({"enabled": settings.PAYPAL_ENABLED})


@api_view(["POST"])
@requires_paypal
def create_subscription(request):
    plan = request.data.get("plan")
    plan_id = paypal.plan_ids().get(plan)
    if not plan_id:
        return Response({"error": "Invalid plan"}, status=status.HTTP_400_BAD_REQUEST)

    sub = paypal.create_subscription(
        plan_id=plan_id,
        user=request.user,
        return_url=f"{settings.FRONTEND_URL}/payment/success",
        cancel_url=f"{settings.FRONTEND_URL}/payment/cancel",
    )
    approval_url = next((link["href"] for link in sub["links"] if link["rel"] == "approve"), None)
    return Response({"subscription_id": sub["id"], "approval_url": approval_url})


@api_view(["POST"])
@requires_paypal
def activate_subscription(request):
    subscription_id = request.data.get("subscription_id")
    if not subscription_id:
        return Response({"error": "subscription_id is required"}, status=status.HTTP_400_BAD_REQUEST)

    sub_data = paypal.get_subscription(subscription_id)
    if sub_data.get("status") != "ACTIVE":
        return Response({"error": "Subscription not active"}, status=status.HTTP_400_BAD_REQUEST)
    # Trust PayPal, not the client: the subscription must belong to this user,
    # and the plan comes from the PayPal plan id rather than a query parameter.
    if sub_data.get("custom_id") != str(request.user.pk):
        return Response({"error": "Subscription does not belong to this user"}, status=status.HTTP_403_FORBIDDEN)
    plan = next((name for name, pid in paypal.plan_ids().items() if pid == sub_data.get("plan_id")), None)
    if plan is None:
        return Response({"error": "Unknown plan"}, status=status.HTTP_400_BAD_REQUEST)

    Subscription.objects.update_or_create(
        user=request.user,
        defaults={"plan": plan, "paypal_subscription_id": subscription_id, "status": "active"},
    )
    return Response({"success": True, "plan": plan})


@api_view(["POST"])
@requires_paypal
def cancel_subscription(request):
    sub = Subscription.objects.filter(user=request.user, status="active").first()
    if sub is None:
        return Response({"error": "No active subscription"}, status=status.HTTP_404_NOT_FOUND)
    paypal.cancel_subscription(sub.paypal_subscription_id)
    sub.status = "cancelled"
    sub.save(update_fields=["status"])
    return Response({"success": True})


@api_view(["GET"])
def my_subscription(request):
    # Works with payments disabled too: existing subscriptions stay visible.
    sub = (
        Subscription.objects.filter(user=request.user, status="active")
        .values("plan", "status")
        .first()
    )
    return Response(sub or {"plan": "basic", "status": "free"})


@api_view(["POST"])
@permission_classes([AllowAny])
@requires_paypal
def paypal_webhook(request):
    if not paypal.verify_webhook(request):
        return Response({"error": "Invalid signature"}, status=status.HTTP_400_BAD_REQUEST)

    if request.data.get("event_type") in (
        "BILLING.SUBSCRIPTION.CANCELLED",
        "BILLING.SUBSCRIPTION.EXPIRED",
        "BILLING.SUBSCRIPTION.SUSPENDED",
    ):
        new_status = "expired" if request.data["event_type"].endswith("EXPIRED") else "cancelled"
        sub_id = request.data.get("resource", {}).get("id")
        Subscription.objects.filter(paypal_subscription_id=sub_id).update(status=new_status)

    return Response({"status": "ok"})
