import csv
import io
from datetime import timedelta
from unittest import mock

import requests
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken

from api.models import Subscription

from .audit import client_ip
from .models import AuditLog

User = get_user_model()
PASSWORD = "S3cure-pass!"


class AdminTestBase(APITestCase):
    def setUp(self):
        cache.clear()  # reset throttle counters
        self.superuser = User.objects.create_user(
            username="root", email="root@example.com", password=PASSWORD, is_staff=True, is_superuser=True
        )
        self.staff = User.objects.create_user(
            username="staffer", email="staff@example.com", password=PASSWORD, is_staff=True
        )
        self.alice = User.objects.create_user(username="alice", email="alice@example.com", password=PASSWORD)
        self.bob = User.objects.create_user(
            username="bob", email="bob@example.com", password=PASSWORD, first_name="Robert", is_active=False
        )

    def as_user(self, user):
        self.client.force_authenticate(user)
        return self.client

    def sub(self, user, plan="pro", status="active", expires_at=None, pid=None):
        return Subscription.objects.create(
            user=user, plan=plan, status=status, expires_at=expires_at,
            paypal_subscription_id=pid or f"I-{user.username}",
        )

    def last_audit(self):
        return AuditLog.objects.order_by("-pk").first()


class AccessTests(AdminTestBase):
    ENDPOINTS = [
        "/admin-api/stats/", "/admin-api/system/", "/admin-api/users/", "/admin-api/users/export/",
        "/admin-api/subscriptions/", "/admin-api/subscriptions/export/", "/admin-api/audit-log/",
    ]

    def test_anonymous_gets_401(self):
        for url in self.ENDPOINTS:
            self.assertEqual(self.client.get(url).status_code, 401, url)

    def test_non_staff_gets_403(self):
        self.as_user(self.alice)
        for url in self.ENDPOINTS:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.assertEqual(self.client.post("/admin-api/users/bulk/", {}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(f"/admin-api/users/{self.bob.pk}/").status_code, 403)

    def test_jwt_bearer_works_for_staff(self):
        token = str(RefreshToken.for_user(self.staff).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(self.client.get("/admin-api/users/").status_code, 200)

    def test_django_admin_moved(self):
        self.assertEqual(self.client.get("/admin/").status_code, 404)
        self.assertIn(self.client.get("/django-admin/").status_code, (301, 302))


class UserListTests(AdminTestBase):
    def test_list_shape_and_null_subscription(self):
        self.sub(self.alice, plan="ultimate")
        r = self.as_user(self.staff).get("/admin-api/users/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(set(r.data), {"count", "next", "previous", "results"})
        self.assertEqual(r.data["count"], 4)
        by_name = {u["username"]: u for u in r.data["results"]}
        self.assertIsNone(by_name["bob"]["subscription"])
        self.assertEqual(
            set(by_name["alice"]["subscription"]),
            {"id", "plan", "status", "expires_at", "paypal_subscription_id", "created_at", "is_manual"},
        )
        self.assertEqual(
            set(by_name["alice"]),
            {"id", "username", "email", "first_name", "last_name", "is_active", "is_staff", "effective_plan",
             "is_superuser", "date_joined", "last_login", "subscription"},
        )

    def test_search_filters_and_ordering(self):
        c = self.as_user(self.staff)
        self.assertEqual([u["username"] for u in c.get("/admin-api/users/?search=robert").data["results"]], ["bob"])
        self.assertEqual([u["username"] for u in c.get("/admin-api/users/?search=ALICE@").data["results"]], ["alice"])
        self.assertEqual(c.get("/admin-api/users/?is_active=false").data["count"], 1)
        self.assertEqual(c.get("/admin-api/users/?is_staff=true").data["count"], 2)
        names = [u["username"] for u in c.get("/admin-api/users/?ordering=username").data["results"]]
        self.assertEqual(names, sorted(names))
        names = [u["username"] for u in c.get("/admin-api/users/?ordering=-username").data["results"]]
        self.assertEqual(names, sorted(names, reverse=True))
        # unknown ordering falls back instead of erroring
        self.assertEqual(c.get("/admin-api/users/?ordering=password").status_code, 200)
        # NULL last_login sorts last in both directions
        User.objects.filter(pk=self.alice.pk).update(last_login=timezone.now())
        for o in ("last_login", "-last_login"):
            first = c.get(f"/admin-api/users/?ordering={o}").data["results"][0]["username"]
            self.assertEqual(first, "alice")

    def test_plan_filter_ignores_inactive_subscriptions(self):
        self.sub(self.alice, plan="pro")
        self.sub(self.bob, plan="ultimate", status="cancelled")
        self.sub(self.staff, plan="ultimate", expires_at=timezone.now() - timedelta(days=1))
        c = self.as_user(self.superuser)
        self.assertEqual([u["username"] for u in c.get("/admin-api/users/?plan=pro").data["results"]], ["alice"])
        self.assertEqual(c.get("/admin-api/users/?plan=ultimate").data["count"], 0)
        basic = {u["username"] for u in c.get("/admin-api/users/?plan=basic").data["results"]}
        self.assertEqual(basic, {"root", "staffer", "bob"})

    def test_pagination(self):
        for i in range(30):
            User.objects.create_user(username=f"u{i:02d}", email=f"u{i}@example.com", password=PASSWORD)
        c = self.as_user(self.staff)
        r = c.get("/admin-api/users/")
        self.assertEqual((r.data["count"], len(r.data["results"])), (34, 25))
        self.assertIsNotNone(r.data["next"])
        self.assertEqual(len(c.get("/admin-api/users/?page=2").data["results"]), 9)
        self.assertEqual(len(c.get("/admin-api/users/?page_size=10").data["results"]), 10)
        self.assertEqual(len(c.get("/admin-api/users/?page_size=1000").data["results"]), 34)

    def test_list_has_constant_query_count(self):
        for i in range(10):
            u = User.objects.create_user(username=f"n{i}", email=f"n{i}@example.com", password=PASSWORD)
            self.sub(u)
        c = self.as_user(self.staff)
        with self.assertNumQueries(2):  # count + page (subscription is joined)
            c.get("/admin-api/users/")


class UserMutationTests(AdminTestBase):
    def test_create_user(self):
        r = self.as_user(self.staff).post(
            "/admin-api/users/",
            {"username": "carol", "email": "Carol@Example.com", "password": "An0ther-pass!"},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        self.assertNotIn("password", r.data)
        self.assertIsNone(r.data["subscription"])
        carol = User.objects.get(username="carol")
        self.assertEqual(carol.email, "carol@example.com")
        self.assertTrue(carol.check_password("An0ther-pass!"))
        entry = self.last_audit()
        self.assertEqual((entry.action, entry.target_id), ("user.create", str(carol.pk)))
        self.assertNotIn("An0ther", str(entry.details))

    def test_create_validates(self):
        c = self.as_user(self.staff)
        dup = c.post("/admin-api/users/", {"username": "x", "email": "ALICE@example.com", "password": "An0ther-pass!"}, format="json")
        self.assertEqual(dup.status_code, 400)
        weak = c.post("/admin-api/users/", {"username": "x", "email": "x@example.com", "password": "12345678"}, format="json")
        self.assertEqual(weak.status_code, 400)
        self.assertEqual(AuditLog.objects.count(), 0)

    def test_staff_cannot_create_staff_but_superuser_can(self):
        body = {"username": "dave", "email": "dave@example.com", "password": "An0ther-pass!", "is_staff": True}
        self.assertEqual(self.as_user(self.staff).post("/admin-api/users/", body, format="json").status_code, 400)
        self.assertFalse(User.objects.filter(username="dave").exists())
        self.assertEqual(self.as_user(self.superuser).post("/admin-api/users/", body, format="json").status_code, 201)

    def test_patch_user_logs_changes(self):
        r = self.as_user(self.staff).patch(
            f"/admin-api/users/{self.alice.pk}/", {"first_name": "Alice", "is_active": False}, format="json"
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.alice.refresh_from_db()
        self.assertEqual((self.alice.first_name, self.alice.is_active), ("Alice", False))
        entry = self.last_audit()
        self.assertEqual(entry.action, "user.update")
        self.assertEqual(entry.actor, self.staff)
        self.assertEqual(entry.details["changes"]["is_active"], {"old": True, "new": False})
        self.assertEqual(entry.details["changes"]["first_name"], {"old": "", "new": "Alice"})

    def test_patch_rejects_duplicate_email(self):
        r = self.as_user(self.staff).patch(f"/admin-api/users/{self.alice.pk}/", {"email": "BOB@example.com"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_non_superuser_cannot_set_is_staff(self):
        r = self.as_user(self.staff).patch(f"/admin-api/users/{self.alice.pk}/", {"is_staff": True}, format="json")
        self.assertEqual(r.status_code, 400)
        self.alice.refresh_from_db()
        self.assertFalse(self.alice.is_staff)
        self.assertEqual(AuditLog.objects.count(), 0)
        ok = self.as_user(self.superuser).patch(f"/admin-api/users/{self.alice.pk}/", {"is_staff": True}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.alice.refresh_from_db()
        self.assertTrue(self.alice.is_staff)

    def test_cannot_deactivate_or_unstaff_self(self):
        c = self.as_user(self.superuser)
        self.assertEqual(c.patch(f"/admin-api/users/{self.superuser.pk}/", {"is_active": False}, format="json").status_code, 400)
        self.assertEqual(c.patch(f"/admin-api/users/{self.superuser.pk}/", {"is_staff": False}, format="json").status_code, 400)
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_active and self.superuser.is_staff)

    def test_non_superuser_cannot_modify_superuser(self):
        c = self.as_user(self.staff)
        self.assertEqual(c.patch(f"/admin-api/users/{self.superuser.pk}/", {"is_active": False}, format="json").status_code, 403)
        self.assertEqual(
            c.post(f"/admin-api/users/{self.superuser.pk}/set-password/", {"password": "An0ther-pass!"}, format="json").status_code, 403
        )
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_active)
        self.assertTrue(self.superuser.check_password(PASSWORD))

    def test_delete_requires_superuser(self):
        self.assertEqual(self.as_user(self.staff).delete(f"/admin-api/users/{self.alice.pk}/").status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.alice.pk).exists())
        self.assertEqual(AuditLog.objects.count(), 0)

        pk = self.alice.pk
        self.assertEqual(self.as_user(self.superuser).delete(f"/admin-api/users/{pk}/").status_code, 204)
        self.assertFalse(User.objects.filter(pk=pk).exists())
        entry = self.last_audit()
        self.assertEqual((entry.action, entry.target_id, entry.target_repr), ("user.delete", str(pk), "alice"))

    def test_cannot_delete_self(self):
        r = self.as_user(self.superuser).delete(f"/admin-api/users/{self.superuser.pk}/")
        self.assertEqual(r.status_code, 400)
        self.assertTrue(User.objects.filter(pk=self.superuser.pk).exists())

    def test_set_password(self):
        c = self.as_user(self.staff)
        self.assertEqual(c.post(f"/admin-api/users/{self.alice.pk}/set-password/", {"password": "12345678"}, format="json").status_code, 400)
        refresh = RefreshToken.for_user(self.alice)
        r = c.post(f"/admin-api/users/{self.alice.pk}/set-password/", {"password": "Brand-new-pw-77"}, format="json")
        self.assertEqual(r.status_code, 204)
        self.alice.refresh_from_db()
        self.assertTrue(self.alice.check_password("Brand-new-pw-77"))
        entry = self.last_audit()
        self.assertEqual(entry.action, "user.set_password")
        self.assertNotIn("Brand-new", str(entry.details) + entry.target_repr)
        # the old refresh token no longer works
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=refresh["jti"]).exists())

    def test_unknown_user_404(self):
        c = self.as_user(self.staff)
        self.assertEqual(c.get("/admin-api/users/999999/").status_code, 404)
        self.assertEqual(c.post("/admin-api/users/999999/set-password/", {"password": "Brand-new-pw-77"}, format="json").status_code, 404)
        self.assertEqual(c.post("/admin-api/users/999999/grant-subscription/", {"plan": "pro"}, format="json").status_code, 404)


class SubscriptionGrantTests(AdminTestBase):
    def test_grant_creates_then_updates(self):
        c = self.as_user(self.staff)
        url = f"/admin-api/users/{self.alice.pk}/grant-subscription/"
        expires = (timezone.now() + timedelta(days=30)).replace(microsecond=0)
        r = c.post(url, {"plan": "pro", "expires_at": expires.isoformat()}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data["plan"], r.data["status"], r.data["is_manual"]), ("pro", "active", True))
        self.assertEqual(r.data["user"]["username"], "alice")
        first_id = Subscription.objects.get(user=self.alice).paypal_subscription_id
        self.assertTrue(first_id.startswith("manual-"))
        self.assertEqual(self.last_audit().action, "user.grant_subscription")

        r = c.post(url, {"plan": "ultimate", "expires_at": None}, format="json")
        self.assertEqual(r.status_code, 200)
        sub = Subscription.objects.get(user=self.alice)
        self.assertEqual((sub.plan, sub.status, sub.expires_at), ("ultimate", "active", None))
        self.assertNotEqual(sub.paypal_subscription_id, first_id)
        self.assertEqual(Subscription.objects.filter(user=self.alice).count(), 1)
        self.assertEqual(AuditLog.objects.filter(action="user.grant_subscription").count(), 2)

    def test_grant_validation(self):
        c = self.as_user(self.staff)
        url = f"/admin-api/users/{self.alice.pk}/grant-subscription/"
        self.assertEqual(c.post(url, {"plan": "gold"}, format="json").status_code, 400)
        past = (timezone.now() - timedelta(days=1)).isoformat()
        self.assertEqual(c.post(url, {"plan": "pro", "expires_at": past}, format="json").status_code, 400)

    def test_revoke(self):
        sub = self.sub(self.alice)
        c = self.as_user(self.staff)
        self.assertEqual(c.post(f"/admin-api/users/{self.alice.pk}/revoke-subscription/").status_code, 204)
        sub.refresh_from_db()
        self.assertEqual(sub.status, "cancelled")
        self.assertEqual(self.last_audit().action, "user.revoke_subscription")
        self.assertEqual(c.post(f"/admin-api/users/{self.bob.pk}/revoke-subscription/").status_code, 404)

    def test_subscription_list_filters_and_patch_delete(self):
        a = self.sub(self.alice, plan="pro", pid="I-AAA")
        self.sub(self.bob, plan="ultimate", status="cancelled", pid="I-BBB")
        c = self.as_user(self.staff)
        r = c.get("/admin-api/subscriptions/")
        self.assertEqual(r.data["count"], 2)
        self.assertEqual(set(r.data["results"][0]), {"id", "plan", "status", "expires_at", "paypal_subscription_id", "created_at", "is_manual", "user"})
        self.assertEqual(set(r.data["results"][0]["user"]), {"id", "username", "email"})
        self.assertEqual(c.get("/admin-api/subscriptions/?plan=ultimate").data["count"], 1)
        self.assertEqual(c.get("/admin-api/subscriptions/?status=active").data["count"], 1)
        self.assertEqual(c.get("/admin-api/subscriptions/?search=i-bbb").data["count"], 1)
        self.assertEqual(c.get("/admin-api/subscriptions/?search=alice@").data["count"], 1)
        self.assertEqual(c.get("/admin-api/subscriptions/?ordering=expires_at").status_code, 200)

        r = c.patch(f"/admin-api/subscriptions/{a.pk}/", {"plan": "ultimate", "status": "expired"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        entry = self.last_audit()
        self.assertEqual(entry.action, "subscription.update")
        self.assertEqual(entry.details["changes"]["plan"], {"old": "pro", "new": "ultimate"})
        self.assertEqual(c.patch(f"/admin-api/subscriptions/{a.pk}/", {"plan": "gold"}, format="json").status_code, 400)

        self.assertEqual(c.delete(f"/admin-api/subscriptions/{a.pk}/").status_code, 204)
        self.assertFalse(Subscription.objects.filter(pk=a.pk).exists())
        self.assertEqual(self.last_audit().action, "subscription.delete")


class BulkTests(AdminTestBase):
    def test_bulk_skips_self_and_superusers_for_staff(self):
        c = self.as_user(self.staff)
        ids = [self.staff.pk, self.superuser.pk, self.alice.pk, self.bob.pk]
        r = c.post("/admin-api/users/bulk/", {"ids": ids, "action": "deactivate"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data, {"affected": 2})
        for u in (self.staff, self.superuser, self.alice, self.bob):
            u.refresh_from_db()
        self.assertTrue(self.staff.is_active and self.superuser.is_active)
        self.assertFalse(self.alice.is_active or self.bob.is_active)
        entry = self.last_audit()
        self.assertEqual(entry.action, "user.bulk_deactivate")
        self.assertEqual(entry.details["affected"], 2)
        self.assertEqual(entry.details["skipped"], 2)

        r = c.post("/admin-api/users/bulk/", {"ids": ids, "action": "activate"}, format="json")
        self.assertEqual(r.data, {"affected": 2})
        self.alice.refresh_from_db()
        self.assertTrue(self.alice.is_active)

    def test_bulk_delete_requires_superuser_and_skips_self(self):
        c = self.as_user(self.staff)
        r = c.post("/admin-api/users/bulk/", {"ids": [self.alice.pk], "action": "delete"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.alice.pk).exists())

        c = self.as_user(self.superuser)
        r = c.post("/admin-api/users/bulk/", {"ids": [self.superuser.pk, self.alice.pk, self.bob.pk], "action": "delete"}, format="json")
        self.assertEqual(r.data, {"affected": 2})
        self.assertTrue(User.objects.filter(pk=self.superuser.pk).exists())
        self.assertFalse(User.objects.filter(pk__in=[self.alice.pk, self.bob.pk]).exists())
        self.assertEqual(self.last_audit().action, "user.bulk_delete")

    def test_bulk_validation(self):
        c = self.as_user(self.superuser)
        self.assertEqual(c.post("/admin-api/users/bulk/", {"ids": [], "action": "activate"}, format="json").status_code, 400)
        self.assertEqual(c.post("/admin-api/users/bulk/", {"ids": [1], "action": "nuke"}, format="json").status_code, 400)
        self.assertEqual(AuditLog.objects.count(), 0)


class ExportTests(AdminTestBase):
    def parse(self, response):
        return list(csv.reader(io.StringIO(response.content.decode())))

    def test_users_export_filters_and_escapes_formulas(self):
        evil = User.objects.create_user(
            username="=cmd|' /C calc'!A0", email="evil@example.com", password=PASSWORD, first_name="+SUM(1)", last_name="@x"
        )
        self.sub(self.alice)
        r = self.as_user(self.staff).get("/admin-api/users/export/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r["Content-Type"].startswith("text/csv"))
        self.assertIn("attachment", r["Content-Disposition"])
        self.assertIn(".csv", r["Content-Disposition"])
        rows = self.parse(r)
        self.assertEqual(rows[0][:3], ["id", "username", "email"])
        self.assertEqual(len(rows), 6)
        evil_row = next(row for row in rows[1:] if row[2] == "evil@example.com")
        self.assertEqual(evil_row[1], "'=cmd|' /C calc'!A0")
        self.assertEqual(evil_row[3], "'+SUM(1)")
        self.assertEqual(evil_row[4], "'@x")
        self.assertEqual(evil.pk, int(evil_row[0]))  # numeric ids are untouched

        entry = self.last_audit()
        self.assertEqual(entry.action, "user.export")
        self.assertEqual(entry.details["rows"], 5)

        r = self.as_user(self.staff).get("/admin-api/users/export/?plan=pro&is_active=true")
        rows = self.parse(r)
        self.assertEqual([row[1] for row in rows[1:]], ["alice"])
        self.assertEqual(self.last_audit().details["filters"], {"plan": "pro", "is_active": "true"})

    def test_subscriptions_export(self):
        self.sub(self.alice, plan="pro", pid="=HYPERLINK(\"http://x\")")
        self.sub(self.bob, plan="ultimate", status="cancelled", pid="I-2")
        c = self.as_user(self.staff)
        rows = self.parse(c.get("/admin-api/subscriptions/export/?status=active"))
        self.assertEqual(len(rows), 2)
        self.assertTrue(rows[1][6].startswith("'="))
        self.assertEqual(self.last_audit().action, "subscription.export")
        self.assertEqual(c.get("/admin-api/subscriptions/export/").status_code, 200)

    def test_export_not_swallowed_by_pk_route(self):
        self.assertEqual(self.as_user(self.staff).get("/admin-api/users/export/").status_code, 200)


class AuditLogTests(AdminTestBase):
    def test_every_mutation_writes_one_audit_entry(self):
        c = self.as_user(self.superuser)
        sub = self.sub(self.bob)
        actions = [
            lambda: c.post("/admin-api/users/", {"username": "n1", "email": "n1@example.com", "password": "An0ther-pass!"}, format="json"),
            lambda: c.patch(f"/admin-api/users/{self.alice.pk}/", {"last_name": "Smith"}, format="json"),
            lambda: c.post(f"/admin-api/users/{self.alice.pk}/set-password/", {"password": "Brand-new-pw-77"}, format="json"),
            lambda: c.post(f"/admin-api/users/{self.alice.pk}/grant-subscription/", {"plan": "pro"}, format="json"),
            lambda: c.post(f"/admin-api/users/{self.alice.pk}/revoke-subscription/"),
            lambda: c.post("/admin-api/users/bulk/", {"ids": [self.bob.pk], "action": "activate"}, format="json"),
            lambda: c.get("/admin-api/users/export/"),
            lambda: c.patch(f"/admin-api/subscriptions/{sub.pk}/", {"status": "expired"}, format="json"),
            lambda: c.get("/admin-api/subscriptions/export/"),
            lambda: c.delete(f"/admin-api/subscriptions/{sub.pk}/"),
            lambda: c.delete(f"/admin-api/users/{self.bob.pk}/"),
        ]
        for i, act in enumerate(actions, start=1):
            before = AuditLog.objects.count()
            r = act()
            self.assertLess(r.status_code, 300, (i, r.status_code))
            self.assertEqual(AuditLog.objects.count(), before + 1, i)
            entry = self.last_audit()
            self.assertEqual(entry.actor, self.superuser)
            self.assertTrue(entry.details is not None)
        self.assertEqual(AuditLog.objects.filter(ip__isnull=True).count(), 0)

    def test_reads_do_not_write_audit(self):
        c = self.as_user(self.staff)
        for url in ("/admin-api/users/", "/admin-api/stats/", "/admin-api/system/", "/admin-api/audit-log/"):
            c.get(url)
        self.assertEqual(AuditLog.objects.count(), 0)

    def test_audit_list_search_filter_shape(self):
        c = self.as_user(self.staff)
        c.patch(f"/admin-api/users/{self.alice.pk}/", {"last_name": "Smith"}, format="json")
        c.post(f"/admin-api/users/{self.bob.pk}/grant-subscription/", {"plan": "pro"}, format="json")
        r = c.get("/admin-api/audit-log/")
        self.assertEqual(r.data["count"], 2)
        self.assertEqual(r.data["results"][0]["action"], "user.grant_subscription")  # newest first
        self.assertEqual(
            set(r.data["results"][0]),
            {"id", "actor", "action", "target_type", "target_id", "target_repr", "details", "ip", "created_at"},
        )
        self.assertEqual(r.data["results"][0]["actor"], {"id": self.staff.pk, "username": "staffer"})
        self.assertEqual(c.get("/admin-api/audit-log/?action=user.update").data["count"], 1)
        self.assertEqual(c.get("/admin-api/audit-log/?search=alice").data["count"], 1)
        self.assertEqual(c.get("/admin-api/audit-log/?search=staffer").data["count"], 2)

    def test_entry_without_actor_or_snapshot_has_null_actor(self):
        AuditLog.objects.create(actor=None, action="x")
        r = self.as_user(self.staff).get("/admin-api/audit-log/")
        self.assertIsNone(r.data["results"][0]["actor"])

    def test_log_snapshots_actor_username(self):
        self.as_user(self.staff).patch(f"/admin-api/users/{self.alice.pk}/", {"last_name": "Smith"}, format="json")
        self.assertEqual(self.last_audit().actor_username, "staffer")

    def test_deleted_actor_is_still_attributed_from_the_snapshot(self):
        c = self.as_user(self.superuser)
        # a second admin does something, then their account is removed
        self.as_user(self.staff).patch(f"/admin-api/users/{self.alice.pk}/", {"last_name": "Smith"}, format="json")
        self.staff.delete()
        entry = self.last_audit()
        self.assertIsNone(entry.actor_id)
        r = c.get("/admin-api/audit-log/")
        self.assertEqual(r.data["results"][0]["actor"], {"id": None, "username": "staffer"})
        # search by actor username works through the snapshot, too
        self.assertEqual(c.get("/admin-api/audit-log/?search=staffer").data["count"], 1)
        self.assertEqual(c.get("/admin-api/audit-log/?search=nobody-here").data["count"], 0)

    def test_client_ip_ignores_forwarded_header_by_default(self):
        c = self.as_user(self.staff)
        c.patch(f"/admin-api/users/{self.alice.pk}/", {"last_name": "A"}, format="json", HTTP_X_FORWARDED_FOR="6.6.6.6")
        self.assertEqual(self.last_audit().ip, "127.0.0.1")

    def test_client_ip_trusts_forwarded_header_when_enabled(self):
        class Req:
            META = {"REMOTE_ADDR": "10.0.0.1", "HTTP_X_FORWARDED_FOR": "203.0.113.9, 10.0.0.1"}

        with override_settings(TRUST_X_FORWARDED_FOR=True):
            self.assertEqual(client_ip(Req), "203.0.113.9")
            Req.META["HTTP_X_FORWARDED_FOR"] = "not-an-ip"
            self.assertEqual(client_ip(Req), "10.0.0.1")
        self.assertEqual(client_ip(Req), "10.0.0.1")

    def test_audit_model_admin_is_append_only(self):
        from django.contrib import admin as dj_admin
        from adminpanel.admin import AuditLogAdmin

        model_admin = AuditLogAdmin(AuditLog, dj_admin.site)
        req = type("R", (), {"user": self.superuser})()
        self.assertFalse(model_admin.has_add_permission(req))
        self.assertFalse(model_admin.has_change_permission(req))
        self.assertFalse(model_admin.has_delete_permission(req))


class StatsAndSystemTests(AdminTestBase):
    def test_stats_shape_and_counts(self):
        now = timezone.now()
        old = User.objects.create_user(username="old", email="old@example.com", password=PASSWORD)
        User.objects.filter(pk=old.pk).update(date_joined=now - timedelta(days=20))
        ancient = User.objects.create_user(username="ancient", email="anc@example.com", password=PASSWORD)
        User.objects.filter(pk=ancient.pk).update(date_joined=now - timedelta(days=90))

        self.sub(self.alice, plan="pro")
        self.sub(self.bob, plan="ultimate", expires_at=now + timedelta(days=5))
        self.sub(self.staff, plan="ultimate", status="cancelled")
        self.sub(old, plan="pro", status="expired")
        self.sub(ancient, plan="pro", expires_at=now - timedelta(days=1))  # lapsed

        AuditLog.objects.create(actor=self.staff, action="seed")
        r = self.as_user(self.staff).get("/admin-api/stats/")
        self.assertEqual(r.status_code, 200)
        d = r.data
        self.assertEqual(set(d), {"users", "subscriptions", "mrr", "signups_daily", "subscriptions_daily",
                                  "payments_enabled", "recent_users", "recent_actions"})
        self.assertEqual(d["users"], {"total": 6, "active": 5, "staff": 2, "new_7d": 4, "new_30d": 5})
        self.assertEqual(d["subscriptions"], {"active": 2, "cancelled": 1, "expired": 2, "by_plan": {"pro": 1, "ultimate": 1}})
        self.assertAlmostEqual(d["mrr"], 9.99 + 19.99, places=2)
        self.assertFalse(d["payments_enabled"])

        self.assertEqual(len(d["signups_daily"]), 30)
        self.assertEqual(set(d["signups_daily"][0]), {"date", "count"})
        self.assertEqual(d["signups_daily"][-1]["date"], now.date().isoformat())
        self.assertEqual(sum(x["count"] for x in d["signups_daily"]), 5)  # the 90-day-old one is outside the window
        self.assertEqual(d["signups_daily"][-1]["count"], 4)
        self.assertEqual(len(d["subscriptions_daily"]), 30)
        self.assertEqual(sum(x["count"] for x in d["subscriptions_daily"]), 5)

        self.assertEqual(len(d["recent_users"]), 5)
        self.assertEqual(set(d["recent_users"][0]), {"id", "username", "email", "first_name", "last_name", "is_active",
                                                     "is_staff", "is_superuser", "date_joined", "last_login", "subscription", "effective_plan"})
        self.assertEqual(d["recent_actions"][0]["action"], "seed")

    def test_stats_query_count_is_bounded(self):
        for i in range(15):
            u = User.objects.create_user(username=f"m{i}", email=f"m{i}@example.com", password=PASSWORD)
            self.sub(u)
            AuditLog.objects.create(actor=u, action="seed")
        c = self.as_user(self.staff)
        with self.assertNumQueries(6):
            c.get("/admin-api/stats/")

    def test_system_shape(self):
        r = self.as_user(self.staff).get("/admin-api/system/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(
            set(r.data),
            {"debug", "payments_enabled", "paypal_mode", "django_version", "python_version", "database", "server_time", "counts"},
        )
        self.assertEqual(r.data["database"], {"vendor": "postgresql", "ok": True})
        self.assertEqual(r.data["counts"], {"users": 4, "subscriptions": 0, "audit_entries": 0})


class AccountsExposeStaffFlagsTests(AdminTestBase):
    def test_login_and_me_include_staff_flags(self):
        r = self.client.post("/accounts/login/", {"email": "root@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["user"]["is_staff"])
        self.assertTrue(r.data["user"]["is_superuser"])
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        me = self.client.get("/accounts/me/")
        self.assertTrue(me.data["is_staff"] and me.data["is_superuser"])

        self.client.credentials()
        r = self.client.post("/accounts/login/", {"email": "alice@example.com", "password": PASSWORD}, format="json")
        self.assertFalse(r.data["user"]["is_staff"])
        self.assertFalse(r.data["user"]["is_superuser"])
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        me = self.client.get("/accounts/me/")
        self.assertFalse(me.data["is_staff"] or me.data["is_superuser"])


class PeerStaffProtectionTests(AdminTestBase):
    def setUp(self):
        super().setUp()
        self.peer = User.objects.create_user(
            username="peer", email="peer@example.com", password=PASSWORD, is_staff=True
        )
        self.sub(self.peer, pid="I-peer")

    def assert_peer_untouched(self):
        self.peer.refresh_from_db()
        self.assertTrue(self.peer.is_active)
        self.assertTrue(self.peer.check_password(PASSWORD))
        self.assertEqual(Subscription.objects.get(user=self.peer).status, "active")
        self.assertEqual(AuditLog.objects.count(), 0)

    def test_staff_gets_403_on_other_staff(self):
        c = self.as_user(self.staff)
        base = f"/admin-api/users/{self.peer.pk}/"
        self.assertEqual(c.patch(base, {"is_active": False}, format="json").status_code, 403)
        self.assertEqual(c.post(base + "set-password/", {"password": "Brand-new-pw-77"}, format="json").status_code, 403)
        self.assertEqual(c.post(base + "grant-subscription/", {"plan": "pro", "force": True}, format="json").status_code, 403)
        self.assertEqual(c.post(base + "revoke-subscription/").status_code, 403)
        self.assertEqual(c.delete(base).status_code, 403)
        sub_id = Subscription.objects.get(user=self.peer).pk
        self.assertEqual(c.patch(f"/admin-api/subscriptions/{sub_id}/", {"status": "expired"}, format="json").status_code, 403)
        self.assertEqual(c.delete(f"/admin-api/subscriptions/{sub_id}/").status_code, 403)
        self.assert_peer_untouched()

    def test_staff_may_still_act_on_themselves_and_on_plain_users(self):
        c = self.as_user(self.staff)
        self.assertEqual(c.patch(f"/admin-api/users/{self.staff.pk}/", {"last_name": "Me"}, format="json").status_code, 200)
        self.assertEqual(
            c.post(f"/admin-api/users/{self.staff.pk}/set-password/", {"password": "Brand-new-pw-77"}, format="json").status_code, 204
        )
        self.assertEqual(c.post(f"/admin-api/users/{self.staff.pk}/grant-subscription/", {"plan": "pro"}, format="json").status_code, 201)
        self.assertEqual(c.post(f"/admin-api/users/{self.staff.pk}/revoke-subscription/").status_code, 204)
        self.assertEqual(c.patch(f"/admin-api/users/{self.alice.pk}/", {"last_name": "A"}, format="json").status_code, 200)

    def test_superuser_may_act_on_staff(self):
        c = self.as_user(self.superuser)
        base = f"/admin-api/users/{self.peer.pk}/"
        self.assertEqual(c.patch(base, {"last_name": "X"}, format="json").status_code, 200)
        self.assertEqual(c.post(base + "set-password/", {"password": "Brand-new-pw-77"}, format="json").status_code, 204)
        self.assertEqual(c.post(base + "revoke-subscription/").status_code, 204)
        self.assertEqual(c.delete(base).status_code, 204)

    def test_bulk_silently_skips_staff_targets_for_non_superuser(self):
        c = self.as_user(self.staff)
        r = c.post(
            "/admin-api/users/bulk/",
            {"ids": [self.peer.pk, self.superuser.pk, self.alice.pk], "action": "deactivate"},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data, {"affected": 1})
        self.peer.refresh_from_db()
        self.alice.refresh_from_db()
        self.assertTrue(self.peer.is_active)
        self.assertFalse(self.alice.is_active)
        self.assertEqual(self.last_audit().details["skipped"], 2)

    def test_bulk_superuser_reaches_staff(self):
        r = self.as_user(self.superuser).post(
            "/admin-api/users/bulk/", {"ids": [self.peer.pk], "action": "deactivate"}, format="json"
        )
        self.assertEqual(r.data, {"affected": 1})
        self.peer.refresh_from_db()
        self.assertFalse(self.peer.is_active)


class PayPalSubscriptionTests(AdminTestBase):
    def setUp(self):
        super().setUp()
        self.real = self.sub(self.alice, plan="pro", pid="I-REAL123")
        self.grant_url = f"/admin-api/users/{self.alice.pk}/grant-subscription/"
        self.revoke_url = f"/admin-api/users/{self.alice.pk}/revoke-subscription/"
        patcher = mock.patch("api.paypal.cancel_subscription")
        self.cancel = patcher.start()
        self.addCleanup(patcher.stop)

    def assert_unchanged(self):
        sub = Subscription.objects.get(user=self.alice)
        self.assertEqual((sub.plan, sub.status, sub.paypal_subscription_id), ("pro", "active", "I-REAL123"))
        self.assertEqual(AuditLog.objects.count(), 0)

    def test_grant_over_active_paypal_subscription_is_refused(self):
        with override_settings(PAYPAL_ENABLED=True):
            r = self.as_user(self.staff).post(self.grant_url, {"plan": "ultimate"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["code"], "paypal_subscription_active")
        self.cancel.assert_not_called()
        self.assert_unchanged()

    def test_forced_grant_cancels_in_paypal_first_and_audits_previous_id(self):
        with override_settings(PAYPAL_ENABLED=True):
            r = self.as_user(self.staff).post(self.grant_url, {"plan": "ultimate", "force": True}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.cancel.assert_called_once()
        self.assertEqual(self.cancel.call_args.args[0], "I-REAL123")
        sub = Subscription.objects.get(user=self.alice)
        self.assertEqual((sub.plan, sub.status), ("ultimate", "active"))
        self.assertTrue(sub.paypal_subscription_id.startswith("manual-"))
        details = self.last_audit().details
        self.assertEqual(details["previous"]["paypal_subscription_id"], "I-REAL123")
        self.assertTrue(details["forced"] and details["paypal_cancelled"])

    def test_forced_grant_with_paypal_disabled_skips_the_api_call(self):
        with override_settings(PAYPAL_ENABLED=False):
            r = self.as_user(self.staff).post(self.grant_url, {"plan": "ultimate", "force": True}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.cancel.assert_not_called()
        self.assertFalse(self.last_audit().details["paypal_cancelled"])

    def test_forced_grant_paypal_error_is_502_and_changes_nothing(self):
        self.cancel.side_effect = requests.ConnectionError("down")
        with override_settings(PAYPAL_ENABLED=True):
            r = self.as_user(self.staff).post(self.grant_url, {"plan": "ultimate", "force": True}, format="json")
        self.assertEqual(r.status_code, 502)
        self.assert_unchanged()

    def test_grant_over_manual_or_inactive_subscription_needs_no_force(self):
        Subscription.objects.filter(pk=self.real.pk).update(status="cancelled")
        with override_settings(PAYPAL_ENABLED=True):
            r = self.as_user(self.staff).post(self.grant_url, {"plan": "ultimate"}, format="json")
        self.assertEqual(r.status_code, 200)
        # now a manual grant: replacing it is also fine
        with override_settings(PAYPAL_ENABLED=True):
            r = self.as_user(self.staff).post(self.grant_url, {"plan": "pro"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.cancel.assert_not_called()

    def test_revoke_cancels_in_paypal(self):
        with override_settings(PAYPAL_ENABLED=True):
            r = self.as_user(self.staff).post(self.revoke_url)
        self.assertEqual(r.status_code, 204)
        self.cancel.assert_called_once()
        self.assertEqual(self.cancel.call_args.args[0], "I-REAL123")
        self.assertEqual(Subscription.objects.get(user=self.alice).status, "cancelled")
        self.assertTrue(self.last_audit().details["paypal_cancelled"])

    def test_revoke_paypal_error_is_502_and_changes_nothing(self):
        self.cancel.side_effect = requests.Timeout("slow")
        with override_settings(PAYPAL_ENABLED=True):
            r = self.as_user(self.staff).post(self.revoke_url)
        self.assertEqual(r.status_code, 502)
        self.assert_unchanged()

    def test_revoke_without_paypal_enabled_or_for_manual_makes_no_call(self):
        with override_settings(PAYPAL_ENABLED=False):
            self.assertEqual(self.as_user(self.staff).post(self.revoke_url).status_code, 204)
        manual = self.sub(self.bob, pid="manual-abc")
        with override_settings(PAYPAL_ENABLED=True):
            self.assertEqual(self.as_user(self.staff).post(f"/admin-api/users/{self.bob.pk}/revoke-subscription/").status_code, 204)
        manual.refresh_from_db()
        self.assertEqual(manual.status, "cancelled")
        self.cancel.assert_not_called()

    def test_already_cancelled_subscription_is_not_cancelled_again_in_paypal(self):
        Subscription.objects.filter(pk=self.real.pk).update(status="cancelled")
        with override_settings(PAYPAL_ENABLED=True):
            self.assertEqual(self.as_user(self.staff).post(self.revoke_url).status_code, 204)
        self.cancel.assert_not_called()

    def test_subscription_delete_cancels_in_paypal(self):
        with override_settings(PAYPAL_ENABLED=True):
            r = self.as_user(self.staff).delete(f"/admin-api/subscriptions/{self.real.pk}/")
        self.assertEqual(r.status_code, 204)
        self.cancel.assert_called_once()
        self.assertEqual(self.cancel.call_args.args[0], "I-REAL123")
        self.assertFalse(Subscription.objects.filter(pk=self.real.pk).exists())
        self.assertTrue(self.last_audit().details["paypal_cancelled"])

    def test_subscription_delete_paypal_error_is_502_and_changes_nothing(self):
        self.cancel.side_effect = requests.HTTPError("500")
        with override_settings(PAYPAL_ENABLED=True):
            r = self.as_user(self.staff).delete(f"/admin-api/subscriptions/{self.real.pk}/")
        self.assertEqual(r.status_code, 502)
        self.assert_unchanged()


class EffectivePlanTests(AdminTestBase):
    def plans(self, url="/admin-api/users/"):
        r = self.as_user(self.superuser).get(url + ("&" if "?" in url else "?") + "page_size=100")
        return {u["username"]: u["effective_plan"] for u in r.data["results"]}

    def test_effective_plan_matches_the_plan_filter(self):
        now = timezone.now()
        self.sub(self.alice, plan="pro")
        self.sub(self.bob, plan="ultimate", expires_at=now + timedelta(days=3))
        self.sub(self.staff, plan="ultimate", expires_at=now - timedelta(days=1))  # lapsed
        carol = User.objects.create_user(username="carol", email="c@example.com", password=PASSWORD)
        self.sub(carol, plan="pro", status="cancelled")
        plans = self.plans()
        self.assertEqual(
            plans, {"root": "basic", "staffer": "basic", "alice": "pro", "bob": "ultimate", "carol": "basic"}
        )
        # one definition: every user appears under exactly the plan filter that matches their effective_plan
        for plan in ("basic", "pro", "ultimate"):
            listed = set(self.plans(f"/admin-api/users/?plan={plan}"))
            self.assertEqual(listed, {n for n, p in plans.items() if p == plan}, plan)

    def test_detail_and_create_include_effective_plan(self):
        self.sub(self.alice, plan="ultimate")
        c = self.as_user(self.staff)
        self.assertEqual(c.get(f"/admin-api/users/{self.alice.pk}/").data["effective_plan"], "ultimate")
        r = c.post("/admin-api/users/", {"username": "dan", "email": "dan@example.com", "password": "An0ther-pass!"}, format="json")
        self.assertEqual(r.data["effective_plan"], "basic")

    def test_effective_plan_is_read_only(self):
        r = self.as_user(self.staff).patch(f"/admin-api/users/{self.alice.pk}/", {"effective_plan": "pro"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["effective_plan"], "basic")


class SubscriptionExpiryPatchTests(AdminTestBase):
    def test_changed_past_expiry_is_rejected_unchanged_passes(self):
        lapsed = timezone.now().replace(microsecond=0) - timedelta(days=2)
        sub = self.sub(self.alice, expires_at=lapsed)
        c = self.as_user(self.staff)
        url = f"/admin-api/subscriptions/{sub.pk}/"
        past = (timezone.now() - timedelta(days=1)).isoformat()
        r = c.patch(url, {"expires_at": past}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("expires_at", r.data)
        # sending the current (past) value back is not a change
        self.assertEqual(c.patch(url, {"expires_at": lapsed.isoformat(), "plan": "ultimate"}, format="json").status_code, 200)
        # future and null are fine
        future = (timezone.now() + timedelta(days=10)).isoformat()
        self.assertEqual(c.patch(url, {"expires_at": future}, format="json").status_code, 200)
        self.assertEqual(c.patch(url, {"expires_at": None}, format="json").status_code, 200)
        sub.refresh_from_db()
        self.assertIsNone(sub.expires_at)


class CreateUserPasswordErrorTests(AdminTestBase):
    def test_weak_password_error_is_keyed_to_the_password_field(self):
        r = self.as_user(self.staff).post(
            "/admin-api/users/", {"username": "x1", "email": "x1@example.com", "password": "12345678"}, format="json"
        )
        self.assertEqual(r.status_code, 400)
        self.assertIn("password", r.data)
        self.assertNotIn("non_field_errors", r.data)
        self.assertTrue(isinstance(r.data["password"], list) and r.data["password"])


class ExportThrottleTests(AdminTestBase):
    def test_exports_have_their_own_10_per_minute_limit(self):
        c = self.as_user(self.staff)
        codes = [c.get("/admin-api/users/export/").status_code for _ in range(11)]
        self.assertEqual(codes[:10], [200] * 10)
        self.assertEqual(codes[10], 429)
        # normal reads keep their own (admin) limit and are not blocked
        self.assertEqual(c.get("/admin-api/users/").status_code, 200)
        # both exports share the one admin_export counter per user
        self.assertEqual(c.get("/admin-api/subscriptions/export/").status_code, 429)
