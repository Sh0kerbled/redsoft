from rest_framework import serializers

from .images import InvalidImage, process_upload
from .models import FeatureSlide


class UploadedImageField(serializers.FileField):
    """A file field that only accepts what content.images.process_upload accepts
    and yields the re-encoded WebP."""

    def to_internal_value(self, data):
        upload = super().to_internal_value(data)
        try:
            return process_upload(upload)
        except InvalidImage as exc:
            raise serializers.ValidationError(str(exc))


class ImageUploadSerializer(serializers.Serializer):
    image = UploadedImageField()


class FeatureSlideSerializer(serializers.ModelSerializer):
    # Write-only upload; `image_url` is what clients read back.
    image = UploadedImageField(write_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = FeatureSlide
        fields = (
            "id", "image", "image_url",
            "title_en", "title_ru", "title_zh",
            "description_en", "description_ru", "description_zh",
            "is_active", "position", "created_at", "updated_at",
        )
        read_only_fields = ("id", "position", "created_at", "updated_at")
        extra_kwargs = {
            **{f"description_{lang}": {"max_length": 2000} for lang in FeatureSlide.LANGUAGES},
            **{f"title_{lang}": {"trim_whitespace": True} for lang in FeatureSlide.LANGUAGES},
        }

    def get_image_url(self, obj):
        return obj.image.url if obj.image else None
