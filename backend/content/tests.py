import io
import os
import shutil
import tempfile

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image

from adminpanel.models import AuditLog
from adminpanel.tests import AdminTestBase

from .models import FeatureSlide, SiteImage

SITE = "/content/site/"
IMAGES = "/admin-api/content/images/"
SLIDES = "/admin-api/content/slides/"
REORDER = "/admin-api/content/slides/reorder/"


def image_bytes(fmt="PNG", size=(40, 30), mode="RGB", color="red"):
    buf = io.BytesIO()
    Image.new(mode, size, color).save(buf, fmt)
    return buf.getvalue()


def upload(data=None, name="pic.png", content_type="image/png"):
    return SimpleUploadedFile(name, data if data is not None else image_bytes(), content_type=content_type)


class ContentTestBase(AdminTestBase):
    def setUp(self):
        super().setUp()
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=self.media)
        override.enable()
        self.addCleanup(override.disable)
        cache.clear()

    def stored_files(self):
        found = []
        for root, _, files in os.walk(self.media):
            found += [os.path.join(root, f) for f in files]
        return found

    def make_slide(self, title="Main", **extra):
        data = {"image": upload(), "title_en": title, "description_en": "Text", "is_active": "true", **extra}
        resp = self.as_user(self.staff).post(SLIDES, data, format="multipart")
        self.assertEqual(resp.status_code, 201, resp.content)
        return resp.data


class PublicContentTests(ContentTestBase):
    def test_empty_fallback_shape(self):
        resp = self.client.get(SITE)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"images": {"hero": None, "overview_poster": None}, "feature_slides": []})

    def test_public_ignores_a_stale_token(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")
        self.assertEqual(self.client.get(SITE).status_code, 200)

    def test_only_active_slides_in_order_with_all_languages(self):
        a = self.make_slide("A")
        b = self.make_slide("B", title_ru="Б", is_active="false")
        c = self.make_slide("C", title_zh="丙")
        self.client.force_authenticate(None)
        self.as_user(self.staff).post(REORDER, {"ids": [c["id"], b["id"], a["id"]]}, format="json")
        self.client.force_authenticate(None)
        data = self.client.get(SITE).json()
        self.assertEqual([s["id"] for s in data["feature_slides"]], [c["id"], a["id"]])
        first = data["feature_slides"][0]
        self.assertEqual(set(first), {"id", "image", "title", "description"})
        self.assertEqual(first["title"], {"en": "C", "ru": "", "zh": "丙"})
        self.assertTrue(first["image"].startswith("/media/content/"))

    def test_image_override_and_reset(self):
        staff = self.as_user(self.staff)
        self.assertEqual(staff.put(f"{IMAGES}hero/", {"image": upload()}, format="multipart").status_code, 200)
        self.client.force_authenticate(None)
        url = self.client.get(SITE).json()["images"]["hero"]
        self.assertTrue(url.startswith("/media/content/") and url.endswith(".webp"))
        self.as_user(self.staff).delete(f"{IMAGES}hero/")
        self.client.force_authenticate(None)
        self.assertIsNone(self.client.get(SITE).json()["images"]["hero"])


class ContentAccessTests(ContentTestBase):
    ENDPOINTS = [IMAGES, SLIDES, f"{SLIDES}1/"]

    def test_anonymous_gets_401(self):
        for url in self.ENDPOINTS:
            self.assertEqual(self.client.get(url).status_code, 401, url)
        self.assertEqual(self.client.put(f"{IMAGES}hero/", {"image": upload()}, format="multipart").status_code, 401)
        self.assertEqual(self.client.delete(f"{IMAGES}hero/").status_code, 401)
        self.assertEqual(self.client.post(SLIDES, {}, format="multipart").status_code, 401)
        self.assertEqual(self.client.post(REORDER, {"ids": []}, format="json").status_code, 401)

    def test_non_staff_gets_403_and_nothing_is_written(self):
        self.as_user(self.alice)
        for url in self.ENDPOINTS:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.assertEqual(self.client.put(f"{IMAGES}hero/", {"image": upload()}, format="multipart").status_code, 403)
        self.assertEqual(self.client.delete(f"{IMAGES}hero/").status_code, 403)
        data = {"image": upload(), "title_en": "x", "description_en": "y"}
        self.assertEqual(self.client.post(SLIDES, data, format="multipart").status_code, 403)
        self.assertEqual(self.client.post(REORDER, {"ids": []}, format="json").status_code, 403)
        self.assertEqual(self.stored_files(), [])
        self.assertEqual(SiteImage.objects.count() + FeatureSlide.objects.count(), 0)


class ImageSlotTests(ContentTestBase):
    def test_list_shows_slots_and_limits(self):
        resp = self.as_user(self.staff).get(IMAGES)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual([i["slot"] for i in resp.data["images"]], ["hero", "overview_poster"])
        self.assertTrue(all(i["is_default"] and i["url"] is None for i in resp.data["images"]))
        self.assertEqual(resp.data["max_dimension"], 4096)

    def test_upload_valid_png_is_stored_as_webp_under_random_name(self):
        resp = self.as_user(self.staff).put(
            f"{IMAGES}hero/", {"image": upload(name="../../evil name.png")}, format="multipart"
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertFalse(resp.data["is_default"])
        files = self.stored_files()
        self.assertEqual(len(files), 1)
        self.assertEqual(os.path.dirname(files[0]), os.path.join(self.media, "content"))
        self.assertNotIn("evil", files[0])
        with Image.open(files[0]) as stored:
            self.assertEqual(stored.format, "WEBP")
            self.assertEqual(stored.size, (40, 30))
        self.assertEqual(SiteImage.objects.get(slot="hero").image.name, f"content/{os.path.basename(files[0])}")

    def test_jpeg_and_webp_accepted_and_metadata_dropped(self):
        buf = io.BytesIO()
        exif = Image.Exif()
        exif[0x010E] = "secret description"
        Image.new("RGB", (30, 30), "blue").save(buf, "JPEG", exif=exif)
        c = self.as_user(self.staff)
        self.assertEqual(c.put(f"{IMAGES}hero/", {"image": upload(buf.getvalue(), "a.jpg", "image/jpeg")}, format="multipart").status_code, 200)
        self.assertEqual(c.put(f"{IMAGES}overview_poster/", {"image": upload(image_bytes("WEBP"), "a.webp", "image/webp")}, format="multipart").status_code, 200)
        for path in self.stored_files():
            with open(path, "rb") as f:
                self.assertNotIn(b"secret description", f.read())

    def test_rejects_non_image_even_with_image_name_and_type(self):
        resp = self.as_user(self.staff).put(
            f"{IMAGES}hero/", {"image": upload(b"just text, not an image", "x.png", "image/png")}, format="multipart"
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("image", resp.data)
        self.assertEqual(self.stored_files(), [])
        self.assertFalse(SiteImage.objects.exists())

    def test_rejects_svg(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><script>alert(1)</script></svg>'
        for name, ctype in (("a.svg", "image/svg+xml"), ("a.png", "image/png")):
            resp = self.as_user(self.staff).put(f"{IMAGES}hero/", {"image": upload(svg, name, ctype)}, format="multipart")
            self.assertEqual(resp.status_code, 400, name)
        self.assertEqual(self.stored_files(), [])

    def test_rejects_other_image_formats(self):
        for fmt in ("GIF", "BMP"):
            resp = self.as_user(self.staff).put(
                f"{IMAGES}hero/", {"image": upload(image_bytes(fmt), f"a.{fmt.lower()}", "image/png")}, format="multipart"
            )
            self.assertEqual(resp.status_code, 400, fmt)

    def test_spoofed_extension_is_judged_by_content(self):
        # A real PNG named .svg is fine (stored as WebP); the extension plays no role.
        resp = self.as_user(self.staff).put(f"{IMAGES}hero/", {"image": upload(name="real.svg", content_type="image/svg+xml")}, format="multipart")
        self.assertEqual(resp.status_code, 200)

    def test_rejects_truncated_image(self):
        resp = self.as_user(self.staff).put(
            f"{IMAGES}hero/", {"image": upload(image_bytes("PNG", (200, 200))[:120])}, format="multipart"
        )
        self.assertEqual(resp.status_code, 400)

    @override_settings(CONTENT_IMAGE_MAX_BYTES=1000)
    def test_rejects_oversize_file(self):
        big = image_bytes("PNG", (300, 300), color="white") + b"\0" * 2000
        resp = self.as_user(self.staff).put(f"{IMAGES}hero/", {"image": upload(big)}, format="multipart")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(self.stored_files(), [])

    @override_settings(CONTENT_IMAGE_MAX_DIMENSION=50)
    def test_rejects_oversize_dimensions(self):
        resp = self.as_user(self.staff).put(
            f"{IMAGES}hero/", {"image": upload(image_bytes("PNG", (51, 10)))}, format="multipart"
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(self.stored_files(), [])

    @override_settings(CONTENT_IMAGE_MAX_BYTES=1000)
    def test_declared_content_length_over_limit_is_413(self):
        resp = self.as_user(self.staff).put(
            f"{IMAGES}hero/", {"image": upload(b"0" * 600_000)}, format="multipart"
        )
        self.assertEqual(resp.status_code, 413)

    def test_missing_file_is_400_and_unknown_slot_404(self):
        c = self.as_user(self.staff)
        self.assertEqual(c.put(f"{IMAGES}hero/", {}, format="multipart").status_code, 400)
        self.assertEqual(c.put(f"{IMAGES}nope/", {"image": upload()}, format="multipart").status_code, 404)
        self.assertEqual(c.delete(f"{IMAGES}nope/").status_code, 404)

    def test_replace_removes_old_file_and_logs(self):
        c = self.as_user(self.staff)
        c.put(f"{IMAGES}hero/", {"image": upload()}, format="multipart")
        first = self.stored_files()
        c.put(f"{IMAGES}hero/", {"image": upload(image_bytes(color="green"))}, format="multipart")
        second = self.stored_files()
        self.assertEqual(len(second), 1)
        self.assertNotEqual(first, second)
        self.assertEqual(SiteImage.objects.count(), 1)
        audit = self.last_audit()
        self.assertEqual((audit.action, audit.actor_username, audit.target_type), ("content.image_set", "staffer", "siteimage"))
        self.assertEqual(audit.details, {"slot": "hero", "replaced": True})

    def test_reset_deletes_file_row_and_logs(self):
        c = self.as_user(self.staff)
        c.put(f"{IMAGES}hero/", {"image": upload()}, format="multipart")
        resp = c.delete(f"{IMAGES}hero/")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.data["is_default"])
        self.assertEqual(self.stored_files(), [])
        self.assertFalse(SiteImage.objects.exists())
        self.assertEqual(self.last_audit().action, "content.image_reset")
        # Idempotent, and no audit entry when there was nothing to reset.
        count = AuditLog.objects.count()
        self.assertEqual(c.delete(f"{IMAGES}hero/").status_code, 200)
        self.assertEqual(AuditLog.objects.count(), count)


class SlideTests(ContentTestBase):
    def test_create_appends_and_logs(self):
        a = self.make_slide("A")
        b = self.make_slide("B", title_ru="Бе", description_zh="描述")
        self.assertEqual((a["position"], b["position"]), (0, 1))
        self.assertTrue(b["image_url"].startswith("/media/content/"))
        self.assertNotIn("image", b)
        self.assertEqual((b["title_ru"], b["description_zh"], b["is_active"]), ("Бе", "描述", True))
        self.assertEqual(self.last_audit().action, "content.slide_create")
        self.assertEqual(len(self.stored_files()), 2)

    def test_create_validation(self):
        c = self.as_user(self.staff)
        resp = c.post(SLIDES, {"image": upload(b"nope"), "title_en": " ", "description_en": ""}, format="multipart")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(set(resp.data), {"image", "title_en", "description_en"})
        resp = c.post(SLIDES, {"title_en": "T", "description_en": "D"}, format="multipart")
        self.assertEqual(set(resp.data), {"image"})
        resp = c.post(SLIDES, {"image": upload(), "title_en": "T" * 121, "description_en": "D" * 2001}, format="multipart")
        self.assertEqual(set(resp.data), {"title_en", "description_en"})
        self.assertFalse(FeatureSlide.objects.exists())
        self.assertEqual(self.stored_files(), [])

    def test_list_includes_inactive(self):
        self.make_slide("A")
        self.make_slide("B", is_active="false")
        resp = self.as_user(self.staff).get(SLIDES)
        self.assertEqual([s["title_en"] for s in resp.json()], ["A", "B"])
        self.assertEqual([s["is_active"] for s in resp.json()], [True, False])

    def test_update_text_toggle_and_image(self):
        slide = self.make_slide("A")
        c = self.as_user(self.staff)
        resp = c.patch(f"{SLIDES}{slide['id']}/", {"title_ru": "Привет", "is_active": False}, format="json")
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual((resp.data["title_ru"], resp.data["is_active"]), ("Привет", False))
        audit = self.last_audit()
        self.assertEqual(audit.action, "content.slide_update")
        self.assertEqual(audit.details["changes"]["is_active"], {"old": True, "new": False})
        old_files = self.stored_files()
        resp = c.patch(f"{SLIDES}{slide['id']}/", {"image": upload(image_bytes(color="blue"))}, format="multipart")
        self.assertEqual(resp.status_code, 200, resp.content)
        new_files = self.stored_files()
        self.assertEqual(len(new_files), 1)
        self.assertNotEqual(old_files, new_files)
        self.assertTrue(self.last_audit().details["image_replaced"])

    def test_update_with_nothing_changed_writes_no_audit_entry(self):
        slide = self.make_slide("A")
        count = AuditLog.objects.count()
        resp = self.as_user(self.staff).patch(f"{SLIDES}{slide['id']}/", {"title_en": "A"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(AuditLog.objects.count(), count)

    def test_bad_image_on_update_keeps_old_file(self):
        slide = self.make_slide("A")
        resp = self.as_user(self.staff).patch(
            f"{SLIDES}{slide['id']}/", {"image": upload(b"junk")}, format="multipart"
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(len(self.stored_files()), 1)

    def test_delete_removes_file_and_logs(self):
        slide = self.make_slide("A")
        self.assertEqual(len(self.stored_files()), 1)
        resp = self.as_user(self.staff).delete(f"{SLIDES}{slide['id']}/")
        self.assertEqual(resp.status_code, 204)
        self.assertEqual(self.stored_files(), [])
        self.assertFalse(FeatureSlide.objects.exists())
        audit = self.last_audit()
        self.assertEqual((audit.action, audit.target_id), ("content.slide_delete", str(slide["id"])))
        self.assertEqual(self.as_user(self.staff).delete(f"{SLIDES}{slide['id']}/").status_code, 404)

    def test_reorder(self):
        ids = [self.make_slide(t)["id"] for t in "ABC"]
        c = self.as_user(self.staff)
        resp = c.post(REORDER, {"ids": [ids[2], ids[0], ids[1]]}, format="json")
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual([s["id"] for s in resp.json()], [ids[2], ids[0], ids[1]])
        self.assertEqual([s["title_en"] for s in c.get(SLIDES).json()], ["C", "A", "B"])
        self.assertEqual(self.last_audit().action, "content.slide_reorder")
        # A new slide goes to the end.
        new = self.make_slide("D")
        self.assertEqual(new["position"], 3)

    def test_reorder_rejects_stale_or_malformed_lists(self):
        ids = [self.make_slide(t)["id"] for t in "AB"]
        c = self.as_user(self.staff)
        for bad in ([ids[0]], [ids[0], ids[0]], ids + [9999], []):
            self.assertEqual(c.post(REORDER, {"ids": bad}, format="json").status_code, 400, bad)
        self.assertEqual(c.post(REORDER, {"ids": "x"}, format="json").status_code, 400)
        self.assertEqual([s["title_en"] for s in c.get(SLIDES).json()], ["A", "B"])
