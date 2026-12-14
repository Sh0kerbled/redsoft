import uuid

from django.db import models


def content_image_path(instance, filename):
    """Random name: the uploaded file name is never used. process_upload always yields WebP."""
    return f"content/{uuid.uuid4().hex}.webp"


class SiteImage(models.Model):
    """Replacement for one of the bundled site images. A row exists only while
    an override is set; deleting it brings the bundled default back."""

    HERO = "hero"
    OVERVIEW_POSTER = "overview_poster"
    SLOT_CHOICES = [
        (HERO, "Hero dashboard preview"),
        (OVERVIEW_POSTER, "Overview video poster"),
    ]

    slot = models.CharField(max_length=32, choices=SLOT_CHOICES, unique=True)
    image = models.ImageField(upload_to=content_image_path, max_length=255)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.slot


class FeatureSlide(models.Model):
    """A slide of the Features carousel. With no slides in the database the
    site shows its bundled ones."""

    LANGUAGES = ("en", "ru", "zh")

    image = models.ImageField(upload_to=content_image_path, max_length=255)
    title_en = models.CharField(max_length=120)
    title_ru = models.CharField(max_length=120, blank=True)
    title_zh = models.CharField(max_length=120, blank=True)
    description_en = models.TextField()
    description_ru = models.TextField(blank=True)
    description_zh = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    position = models.PositiveIntegerField(default=0, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return self.title_en[:80]
