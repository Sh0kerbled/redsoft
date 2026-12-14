"""The one definition of "which plan does this user have right now".

A subscription counts only while it is status=active and not past expires_at.
Anything else is the free "basic" plan. `active_subscription_q` (database side,
used by the ?plan= filter and the stats) and `effective_plan` (Python side, used
by the serializer) must stay in step, so both live here.
"""

from django.db.models import Q
from django.utils import timezone

BASIC = "basic"


def active_subscription_q(prefix="", now=None):
    """Q matching subscriptions that are status=active and not expired."""
    now = now or timezone.now()
    return Q(**{f"{prefix}status": "active"}) & (
        Q(**{f"{prefix}expires_at__isnull": True}) | Q(**{f"{prefix}expires_at__gt": now})
    )


def is_active(sub, now=None):
    now = now or timezone.now()
    return bool(sub) and sub.status == "active" and (sub.expires_at is None or sub.expires_at > now)


def effective_plan(sub, now=None):
    """"pro" / "ultimate" for a live subscription, otherwise "basic"."""
    return sub.plan if is_active(sub, now) else BASIC
