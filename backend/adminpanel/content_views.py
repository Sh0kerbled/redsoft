"""Admin API for the site content: replaceable site images and the Features slides."""

from django.conf import settings
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.db.models import Max
from rest_framework import serializers, status
from rest_framework.exceptions import APIException
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from content.images import delete_file
from content.models import FeatureSlide, SiteImage
from content.serializers import FeatureSlideSerializer, ImageUploadSerializer

from .audit import log
from .views import AdminAPIView, _diff, _snapshot

SLIDE_TEXT_FIELDS = tuple(f"{p}_{lang}" for p in ("title", "description") for lang in FeatureSlide.LANGUAGES)
SLIDE_EDITABLE = SLIDE_TEXT_FIELDS + ("is_active",)
# Room for the multipart envelope and the text fields on top of the image itself.
BODY_OVERHEAD = 256 * 1024


class PayloadTooLarge(APIException):
    status_code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
    default_detail = "Файл слишком большой."
    default_code = "payload_too_large"


class UploadView(AdminAPIView):
    """Accepts multipart bodies. Oversized ones are refused from the declared
    Content-Length before the body is read (the image itself is re-checked by
    content.images, so a lying header gains nothing)."""

    parser_classes = [MultiPartParser, FormParser, JSONParser]
    pagination_class = None

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # auth, permissions, throttle first
        try:
            declared = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            declared = 0
        if declared > settings.CONTENT_IMAGE_MAX_BYTES + BODY_OVERHEAD:
            raise PayloadTooLarge()


# --- single site images -------------------------------------------------------


def _slot_payload(slot, label, row):
    return {
        "slot": slot,
        "label": label,
        "url": row.image.url if row else None,
        "is_default": row is None,
        "updated_at": row.updated_at if row else None,
    }


def _check_slot(slot):
    if slot not in dict(SiteImage.SLOT_CHOICES):
        raise Http404


class ImageListView(AdminAPIView, APIView):
    def get(self, request):
        rows = {r.slot: r for r in SiteImage.objects.all()}
        return Response(
            {
                "max_bytes": settings.CONTENT_IMAGE_MAX_BYTES,
                "max_dimension": settings.CONTENT_IMAGE_MAX_DIMENSION,
                "images": [_slot_payload(s, label, rows.get(s)) for s, label in SiteImage.SLOT_CHOICES],
            }
        )


class ImageSlotView(UploadView, APIView):
    http_method_names = ["put", "delete", "options"]

    def put(self, request, slot):
        _check_slot(slot)
        serializer = ImageUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_file = serializer.validated_data["image"]
        old_name = row = None
        try:
            with transaction.atomic():
                row = SiteImage.objects.select_for_update().filter(slot=slot).first()
                replaced = row is not None
                if replaced:
                    old_name = row.image.name
                else:
                    row = SiteImage(slot=slot)
                row.image.save("upload.webp", new_file, save=False)  # random name via upload_to
                row.save()
                log(request, "content.image_set", row, {"slot": slot, "replaced": replaced})
        except Exception:
            if row is not None and row.image and row.image.name != old_name:
                delete_file(row.image.name)  # don't leave the new file orphaned
            raise
        delete_file(old_name)  # only once the new image is committed
        return Response(_slot_payload(slot, dict(SiteImage.SLOT_CHOICES)[slot], row))

    def delete(self, request, slot):
        """Reset to the bundled default: drop the override. Idempotent."""
        _check_slot(slot)
        old_name = None
        with transaction.atomic():
            row = SiteImage.objects.select_for_update().filter(slot=slot).first()
            if row is not None:
                old_name = row.image.name
                log(request, "content.image_reset", row, {"slot": slot})
                row.delete()
        delete_file(old_name)
        return Response(_slot_payload(slot, dict(SiteImage.SLOT_CHOICES)[slot], None))


# --- feature slides -----------------------------------------------------------


class SlideListCreateView(UploadView, ListCreateAPIView):
    queryset = FeatureSlide.objects.all()
    serializer_class = FeatureSlideSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        slide = None
        try:
            with transaction.atomic():
                last = FeatureSlide.objects.aggregate(m=Max("position"))["m"]
                slide = serializer.save(position=0 if last is None else last + 1)
                log(request, "content.slide_create", slide, _snapshot(slide, ("title_en", "is_active", "position")))
        except Exception:
            if slide is not None and slide.image:
                delete_file(slide.image.name)
            raise
        return Response(self.get_serializer(slide).data, status=status.HTTP_201_CREATED)


class SlideDetailView(UploadView, RetrieveUpdateDestroyAPIView):
    queryset = FeatureSlide.objects.all()
    serializer_class = FeatureSlideSerializer
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def update(self, request, *args, **kwargs):
        slide = old_name = None
        try:
            with transaction.atomic():
                # Lock the row so concurrent PATCHes can't both read the same old
                # file name and orphan one of the new files.
                slide = get_object_or_404(FeatureSlide.objects.select_for_update(), pk=kwargs["pk"])
                self.check_object_permissions(request, slide)
                before = _snapshot(slide, SLIDE_EDITABLE)
                old_name = slide.image.name
                serializer = self.get_serializer(slide, data=request.data, partial=True)
                serializer.is_valid(raise_exception=True)
                slide = serializer.save()
                details = {"changes": _diff(before, _snapshot(slide, SLIDE_EDITABLE))}
                image_replaced = slide.image.name != old_name
                if image_replaced:
                    details["image_replaced"] = True
                if details["changes"] or image_replaced:
                    log(request, "content.slide_update", slide, details)
        except Exception:
            if slide is not None and slide.image and slide.image.name != old_name:
                delete_file(slide.image.name)
            raise
        if image_replaced:
            delete_file(old_name)
        return Response(self.get_serializer(slide).data)

    def destroy(self, request, *args, **kwargs):
        slide = self.get_object()
        old_name = slide.image.name
        with transaction.atomic():
            log(request, "content.slide_delete", slide, _snapshot(slide, ("title_en", "is_active", "position")))
            slide.delete()
        delete_file(old_name)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReorderSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(min_value=1, max_value=2**31 - 1), max_length=1000)


class SlideReorderView(AdminAPIView, APIView):
    def post(self, request):
        serializer = ReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ids = serializer.validated_data["ids"]
        with transaction.atomic():
            slides = {s.pk: s for s in FeatureSlide.objects.select_for_update()}
            # The list must be exactly the current set: a stale admin page can't
            # silently drop or resurrect slides.
            if len(set(ids)) != len(ids) or set(ids) != set(slides):
                return Response(
                    {"detail": "Список слайдов устарел. Обновите страницу.", "code": "stale_order"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            changed = []
            for position, pk in enumerate(ids):
                if slides[pk].position != position:
                    slides[pk].position = position
                    changed.append(slides[pk])
            if changed:
                FeatureSlide.objects.bulk_update(changed, ["position"])
                log(request, "content.slide_reorder", details={"order": ids})
        return Response(FeatureSlideSerializer(
            FeatureSlide.objects.all(), many=True, context={"request": request}
        ).data)
