from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import FeatureSlide, SiteImage


def public_content():
    """What the public site renders. Image URLs are relative to the site origin."""
    overrides = {img.slot: img.image.url for img in SiteImage.objects.all()}
    slides = FeatureSlide.objects.filter(is_active=True).order_by("position", "id")
    return {
        "images": {slot: overrides.get(slot) for slot, _ in SiteImage.SLOT_CHOICES},
        "feature_slides": [
            {
                "id": s.pk,
                "image": s.image.url,
                "title": {lang: getattr(s, f"title_{lang}") for lang in FeatureSlide.LANGUAGES},
                "description": {lang: getattr(s, f"description_{lang}") for lang in FeatureSlide.LANGUAGES},
            }
            for s in slides
        ],
    }


class SiteContentView(APIView):
    """Public. No authentication at all, so a stale token in the browser can't turn
    the landing page's request into a 401."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(public_content())
