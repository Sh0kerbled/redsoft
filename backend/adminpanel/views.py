import csv
import logging
import platform
import uuid
from datetime import datetime, time, timedelta, timezone as dt_timezone

import django
import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection, transaction
from django.db.models import Count, F, Q
from django.db.models.functions import TruncDate
from django.http import Http404, HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied
from rest_framework.generics import GenericAPIView, ListAPIView, ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from api import paypal
from api.models import Subscription

from .audit import log
from .models import AuditLog
from .permissions import IsStaff
from .plans import active_subscription_q
from .serializers import (
    AdminUserSerializer,
    AuditLogSerializer,
    BulkUserActionSerializer,
    CreateUserSerializer,
    GrantSubscriptionSerializer,
    SetPasswordSerializer,
    SubscriptionSerializer,
)

User = get_user_model()
logger = logging.getLogger(__name__)

USER_ORDERING = {"date_joined", "username", "email", "last_login"}
SUBSCRIPTION_ORDERING = {"created_at", "expires_at"}
USER_EDITABLE = ("username", "email", "first_name", "last_name", "is_active", "is_staff")
SUBSCRIPTION_EDITABLE = ("plan", "status", "expires_at")
EXPORT_MAX_ROWS = 50_000


# --- shared plumbing ----------------------------------------------------------


class AdminThrottle(UserRateThrottle):
    scope = "admin"


class AdminExportThrottle(UserRateThrottle):
    """Extra, tighter limit for the CSV exports (each can read 50k rows)."""

    scope = "admin_export"


class AdminPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100


class AdminAPIView:
    """Staff only, throttled, paginated. Mix into every admin view."""

    permission_classes = [IsStaff]
    throttle_classes = [AdminThrottle]
    pagination_class = AdminPagination


def _bool_param(request, name):
    value = request.query_params.get(name, "").strip().lower()
    if value in ("1", "true"):
        return True
    if value in ("0", "false"):
        return False
    return None


def _order_by(request, allowed, default):
    """Whitelisted ?ordering=(-)field; NULLs always sort last."""
    ordering = request.query_params.get("ordering", "").strip()
    if ordering.lstrip("-") not in allowed:
        ordering = default
    field = ordering.lstrip("-")
    if ordering.startswith("-"):
        return [F(field).desc(nulls_last=True), "-pk"]
    return [F(field).asc(nulls_last=True), "pk"]


def _jsonable(value):
    return value.isoformat() if hasattr(value, "isoformat") else value


def _snapshot(obj, fields):
    return {f: _jsonable(getattr(obj, f)) for f in fields}


def _diff(before, after):
    """{field: {"old": ..., "new": ...}} for the fields that changed."""
    return {f: {"old": before[f], "new": after[f]} for f in after if before[f] != after[f]}


def _is_other_staff(request, user):
    """True when `user` is a staff/superuser account other than the caller."""
    return (user.is_staff or user.is_superuser) and user.pk != request.user.pk


def _guard_staff_target(request, user):
    """Only superusers may act on OTHER staff accounts (stops peer takeover and
    privilege escalation). Everyone may act on themselves and on plain users."""
    if not request.user.is_superuser and _is_other_staff(request, user):
        raise PermissionDenied("Только суперпользователь может изменять других сотрудников.")


class PayPalCancelFailed(APIException):
    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = "Не удалось отменить подписку в PayPal. Ничего не изменено."
    default_code = "paypal_error"


def _is_manual(sub):
    return sub.paypal_subscription_id.startswith("manual-")


def _cancel_in_paypal(sub):
    """Cancel a live PayPal-backed subscription at PayPal before we change our row.

    Returns True when PayPal was called. Does nothing for manual grants, for rows
    that are no longer active (PayPal would refuse them) and when payments are
    disabled. Any PayPal failure raises a 502 so the caller changes nothing.
    """
    if not settings.PAYPAL_ENABLED or _is_manual(sub) or sub.status != "active":
        return False
    try:
        paypal.cancel_subscription(sub.paypal_subscription_id, reason="Cancelled by an administrator")
    except (requests.RequestException, paypal.PayPalDisabled) as exc:
        logger.error("PayPal cancel failed for subscription %s: %s", sub.pk, exc.__class__.__name__)
        raise PayPalCancelFailed()
    return True


def _csv_cell(value):
    """Neutralise spreadsheet formula injection (CSV injection)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if hasattr(value, "isoformat"):
        return value.isoformat()
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def _csv_response(prefix, header, rows):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{prefix}-{timezone.now():%Y-%m-%d}.csv"'
    writer = csv.writer(response)
    writer.writerow(header)
    count = 0
    for row in rows:
        writer.writerow([_csv_cell(v) for v in row])
        count += 1
    return response, count


def _filters_for_log(request, names):
    return {n: request.query_params[n] for n in names if request.query_params.get(n)}


# --- users --------------------------------------------------------------------

USER_FILTER_PARAMS = ("search", "is_active", "is_staff", "plan", "ordering")


def filter_users(request):
    qs = User.objects.select_related("subscription")
    params = request.query_params

    search = params.get("search", "").strip()
    if search:
        qs = qs.filter(
            Q(username__icontains=search)
            | Q(email__icontains=search)
            | Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
        )
    for name in ("is_active", "is_staff"):
        value = _bool_param(request, name)
        if value is not None:
            qs = qs.filter(**{name: value})

    plan = params.get("plan", "").strip()
    if plan:
        active_user_ids = Subscription.objects.filter(active_subscription_q()).values("user_id")
        if plan == "basic":
            qs = qs.exclude(pk__in=active_user_ids)
        elif plan in dict(Subscription.PLAN_CHOICES):
            qs = qs.filter(pk__in=active_user_ids.filter(plan=plan))

    return qs.order_by(*_order_by(request, USER_ORDERING, "-date_joined"))


class UserListCreateView(AdminAPIView, ListCreateAPIView):
    def get_queryset(self):
        return filter_users(self.request)

    def get_serializer_class(self):
        return CreateUserSerializer if self.request.method == "POST" else AdminUserSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            user = serializer.save()
            log(
                request,
                "user.create",
                user,
                {f: _jsonable(getattr(user, f)) for f in ("username", "email", "is_active", "is_staff")},
            )
        return Response(AdminUserSerializer(user, context=self.get_serializer_context()).data, status=201)


class UserDetailView(AdminAPIView, RetrieveUpdateDestroyAPIView):
    queryset = User.objects.select_related("subscription")
    serializer_class = AdminUserSerializer
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def update(self, request, *args, **kwargs):
        user = self.get_object()
        _guard_staff_target(request, user)
        before = _snapshot(user, USER_EDITABLE)
        serializer = self.get_serializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            user = serializer.save()
            changes = _diff(before, _snapshot(user, USER_EDITABLE))
            if changes:
                log(request, "user.update", user, {"changes": changes})
        return Response(self.get_serializer(user).data)

    def destroy(self, request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied("Удалять пользователей может только суперпользователь.")
        user = self.get_object()
        if user.pk == request.user.pk:
            return Response({"detail": "Нельзя удалить самого себя."}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            log(
                request,
                "user.delete",
                user,
                {"username": user.username, "email": user.email, "was_staff": user.is_staff,
                 "was_superuser": user.is_superuser},
            )
            user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserSetPasswordView(AdminAPIView, APIView):
    def post(self, request, pk):
        user = User.objects.filter(pk=pk).first()
        if user is None:
            raise Http404
        _guard_staff_target(request, user)
        serializer = SetPasswordSerializer(data=request.data, context={"user": user})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            user.set_password(serializer.validated_data["password"])
            user.save(update_fields=["password"])
            # Sessions started with the old password must not survive the reset.
            BlacklistedToken.objects.bulk_create(
                [BlacklistedToken(token=t) for t in OutstandingToken.objects.filter(user=user, blacklistedtoken__isnull=True)],
                ignore_conflicts=True,
            )
            log(request, "user.set_password", user, {})  # never record the password
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserGrantSubscriptionView(AdminAPIView, APIView):
    def post(self, request, pk):
        user = User.objects.filter(pk=pk).first()
        if user is None:
            raise Http404
        _guard_staff_target(request, user)
        serializer = GrantSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = serializer.validated_data["plan"]
        expires_at = serializer.validated_data.get("expires_at")
        force = serializer.validated_data["force"]
        with transaction.atomic():
            sub = Subscription.objects.select_for_update().filter(user=user).first()
            created = sub is None
            old = None if created else _snapshot(sub, ("plan", "status", "expires_at", "paypal_subscription_id"))
            paypal_cancelled = False
            if not created and sub.status == "active" and not _is_manual(sub):
                # A real PayPal subscription is still billing: replacing it silently
                # would leave the customer paying for nothing.
                if not force:
                    return Response(
                        {
                            "detail": "У пользователя активная подписка PayPal. Подтвердите замену.",
                            "code": "paypal_subscription_active",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                paypal_cancelled = _cancel_in_paypal(sub)  # 502 (and no change) on failure
            if created:
                sub = Subscription(user=user)
            sub.plan = plan
            sub.status = "active"
            sub.expires_at = expires_at
            sub.paypal_subscription_id = f"manual-{uuid.uuid4().hex}"
            sub.save()
            log(
                request,
                "user.grant_subscription",
                user,
                {
                    "plan": plan,
                    "expires_at": _jsonable(expires_at),
                    "created": created,
                    "previous": old,
                    "forced": force,
                    "paypal_cancelled": paypal_cancelled,
                },
            )
        return Response(SubscriptionSerializer(sub).data, status=201 if created else 200)


class UserRevokeSubscriptionView(AdminAPIView, APIView):
    def post(self, request, pk):
        user = User.objects.filter(pk=pk).first()
        sub = Subscription.objects.filter(user_id=pk).first()
        if user is None or sub is None:
            raise Http404
        _guard_staff_target(request, user)
        with transaction.atomic():
            sub = Subscription.objects.select_for_update().get(pk=sub.pk)
            previous = sub.status
            paypal_cancelled = _cancel_in_paypal(sub)  # 502 (and no change) on failure
            sub.status = "cancelled"
            sub.save(update_fields=["status"])
            log(
                request,
                "user.revoke_subscription",
                user,
                {"plan": sub.plan, "previous_status": previous, "paypal_cancelled": paypal_cancelled},
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserBulkView(AdminAPIView, APIView):
    def post(self, request):
        serializer = BulkUserActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ids = set(serializer.validated_data["ids"])
        action = serializer.validated_data["action"]
        if action == "delete" and not request.user.is_superuser:
            raise PermissionDenied("Удалять пользователей может только суперпользователь.")

        qs = User.objects.filter(pk__in=ids).exclude(pk=request.user.pk)
        if not request.user.is_superuser:
            # Peer staff (and superusers) are silently skipped, never touched.
            qs = qs.exclude(Q(is_staff=True) | Q(is_superuser=True))
        target_ids = sorted(qs.values_list("pk", flat=True))

        with transaction.atomic():
            targets = User.objects.filter(pk__in=target_ids)
            if action == "delete":
                targets.delete()
            else:
                targets.update(is_active=(action == "activate"))
            log(
                request,
                f"user.bulk_{action}",
                details={
                    "requested": len(ids),
                    "affected": len(target_ids),
                    "skipped": len(ids) - len(target_ids),
                    "ids": target_ids,
                },
            )
        return Response({"affected": len(target_ids)})


class UserExportView(AdminAPIView, APIView):
    throttle_classes = AdminAPIView.throttle_classes + [AdminExportThrottle]

    def get(self, request):
        qs = filter_users(request)[:EXPORT_MAX_ROWS]

        def rows():
            for u in qs.iterator(chunk_size=2000):
                sub = getattr(u, "subscription", None)
                yield (
                    u.pk, u.username, u.email, u.first_name, u.last_name, u.is_active, u.is_staff,
                    u.is_superuser, u.date_joined, u.last_login,
                    sub.plan if sub else "", sub.status if sub else "", sub.expires_at if sub else None,
                )

        header = ["id", "username", "email", "first_name", "last_name", "is_active", "is_staff",
                  "is_superuser", "date_joined", "last_login", "plan", "subscription_status",
                  "subscription_expires_at"]
        response, count = _csv_response("users", header, rows())
        log(request, "user.export", details={"filters": _filters_for_log(request, USER_FILTER_PARAMS), "rows": count})
        return response


# --- subscriptions --------------------------------------------------------------

SUBSCRIPTION_FILTER_PARAMS = ("search", "plan", "status", "ordering")


def filter_subscriptions(request):
    qs = Subscription.objects.select_related("user")
    params = request.query_params

    search = params.get("search", "").strip()
    if search:
        qs = qs.filter(
            Q(user__username__icontains=search)
            | Q(user__email__icontains=search)
            | Q(paypal_subscription_id__icontains=search)
        )
    plan = params.get("plan", "").strip()
    if plan:
        qs = qs.filter(plan=plan)
    sub_status = params.get("status", "").strip()
    if sub_status:
        qs = qs.filter(status=sub_status)

    return qs.order_by(*_order_by(request, SUBSCRIPTION_ORDERING, "-created_at"))


class SubscriptionListView(AdminAPIView, ListAPIView):
    serializer_class = SubscriptionSerializer

    def get_queryset(self):
        return filter_subscriptions(self.request)


class SubscriptionDetailView(AdminAPIView, GenericAPIView):
    queryset = Subscription.objects.select_related("user")
    serializer_class = SubscriptionSerializer

    def patch(self, request, pk):
        sub = self.get_object()
        _guard_staff_target(request, sub.user)
        before = _snapshot(sub, SUBSCRIPTION_EDITABLE)
        serializer = self.get_serializer(sub, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            sub = serializer.save()
            changes = _diff(before, _snapshot(sub, SUBSCRIPTION_EDITABLE))
            if changes:
                log(request, "subscription.update", sub, {"changes": changes})
        return Response(self.get_serializer(sub).data)

    def delete(self, request, pk):
        sub = self.get_object()
        _guard_staff_target(request, sub.user)
        with transaction.atomic():
            sub = Subscription.objects.select_for_update().select_related("user").get(pk=sub.pk)
            paypal_cancelled = _cancel_in_paypal(sub)  # 502 (and no change) on failure
            log(
                request,
                "subscription.delete",
                sub,
                {"user_id": sub.user_id, "plan": sub.plan, "status": sub.status,
                 "paypal_subscription_id": sub.paypal_subscription_id, "paypal_cancelled": paypal_cancelled},
            )
            sub.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SubscriptionExportView(AdminAPIView, APIView):
    throttle_classes = AdminAPIView.throttle_classes + [AdminExportThrottle]

    def get(self, request):
        qs = filter_subscriptions(request)[:EXPORT_MAX_ROWS]

        def rows():
            for s in qs.iterator(chunk_size=2000):
                yield (
                    s.pk, s.user.username, s.user.email, s.plan, s.status, s.expires_at,
                    s.paypal_subscription_id, s.paypal_subscription_id.startswith("manual-"), s.created_at,
                )

        header = ["id", "username", "email", "plan", "status", "expires_at",
                  "paypal_subscription_id", "is_manual", "created_at"]
        response, count = _csv_response("subscriptions", header, rows())
        log(
            request,
            "subscription.export",
            details={"filters": _filters_for_log(request, SUBSCRIPTION_FILTER_PARAMS), "rows": count},
        )
        return response


# --- audit log, stats, system -----------------------------------------------------


class AuditLogListView(AdminAPIView, ListAPIView):
    serializer_class = AuditLogSerializer

    def get_queryset(self):
        qs = AuditLog.objects.select_related("actor")
        search = self.request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(Q(target_repr__icontains=search) | Q(actor_username__icontains=search))
        action = self.request.query_params.get("action", "").strip()
        if action:
            qs = qs.filter(action=action)
        return qs.order_by("-created_at", "-pk")


def _daily_counts(qs, field, start, days):
    """Zero-filled [{date, count}] for the `days` days starting at `start` (a date)."""
    rows = (
        qs.annotate(day=TruncDate(field)).values("day").annotate(n=Count("pk")).order_by("day")
    )
    counts = {r["day"]: r["n"] for r in rows}
    return [
        {"date": (d := start + timedelta(days=i)).isoformat(), "count": counts.get(d, 0)}
        for i in range(days)
    ]


class StatsView(AdminAPIView, APIView):
    def get(self, request):
        now = timezone.now()
        days = 30
        start_date = now.date() - timedelta(days=days - 1)
        start = datetime.combine(start_date, time.min, tzinfo=dt_timezone.utc)

        users = User.objects.aggregate(
            total=Count("pk"),
            active=Count("pk", filter=Q(is_active=True)),
            staff=Count("pk", filter=Q(is_staff=True)),
            new_7d=Count("pk", filter=Q(date_joined__gte=now - timedelta(days=7))),
            new_30d=Count("pk", filter=Q(date_joined__gte=now - timedelta(days=30))),
        )

        live = active_subscription_q()
        subs = Subscription.objects.aggregate(
            active=Count("pk", filter=live),
            cancelled=Count("pk", filter=Q(status="cancelled")),
            # "expired" also covers active rows that have run past expires_at.
            expired=Count("pk", filter=Q(status="expired") | (Q(status="active") & Q(expires_at__lte=now))),
            pro=Count("pk", filter=live & Q(plan="pro")),
            ultimate=Count("pk", filter=live & Q(plan="ultimate")),
        )
        by_plan = {"pro": subs.pop("pro"), "ultimate": subs.pop("ultimate")}
        prices = settings.PLAN_PRICES
        mrr = round(sum(prices.get(plan, 0) * n for plan, n in by_plan.items()), 2)

        return Response(
            {
                "users": users,
                "subscriptions": {**subs, "by_plan": by_plan},
                "mrr": mrr,
                "signups_daily": _daily_counts(User.objects.filter(date_joined__gte=start), "date_joined", start_date, days),
                "subscriptions_daily": _daily_counts(
                    Subscription.objects.filter(created_at__gte=start), "created_at", start_date, days
                ),
                "payments_enabled": settings.PAYPAL_ENABLED,
                "recent_users": AdminUserSerializer(
                    User.objects.select_related("subscription").order_by("-date_joined", "-pk")[:5], many=True
                ).data,
                "recent_actions": AuditLogSerializer(
                    AuditLog.objects.select_related("actor").order_by("-created_at", "-pk")[:10], many=True
                ).data,
            }
        )


class SystemView(AdminAPIView, APIView):
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            db_ok = True
        except Exception:  # report health, don't fail the whole endpoint
            db_ok = False
        return Response(
            {
                "debug": settings.DEBUG,
                "payments_enabled": settings.PAYPAL_ENABLED,
                "paypal_mode": settings.PAYPAL_MODE,
                "django_version": django.get_version(),
                "python_version": platform.python_version(),
                "database": {"vendor": connection.vendor, "ok": db_ok},
                "server_time": timezone.now(),
                "counts": {
                    "users": User.objects.count(),
                    "subscriptions": Subscription.objects.count(),
                    "audit_entries": AuditLog.objects.count(),
                },
            }
        )
