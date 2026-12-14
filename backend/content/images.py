"""Validation and re-encoding of images uploaded through the admin panel.

The file is trusted for nothing: not its name, its extension nor the
Content-Type the browser sent. Pillow has to open it as JPEG, PNG or WebP,
inside the size limits, and it is stored as a freshly encoded WebP (that drops
EXIF/ICC/text chunks and anything appended to the original file).
"""

import io
import logging
import warnings

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP")


class InvalidImage(ValueError):
    """The upload is not an acceptable image; the message is shown to the admin."""


def process_upload(upload):
    """Validate an uploaded file and return it re-encoded as a WebP ContentFile."""
    max_bytes = settings.CONTENT_IMAGE_MAX_BYTES
    max_side = settings.CONTENT_IMAGE_MAX_DIMENSION
    if upload.size > max_bytes:
        raise InvalidImage(f"Файл слишком большой (максимум {max_bytes // (1024 * 1024)} МБ).")

    try:
        upload.seek(0)
        with warnings.catch_warnings():
            # Pillow only warns for suspiciously large images: treat that as an error.
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(upload, formats=ALLOWED_FORMATS) as image:
                width, height = image.size
                if max(width, height) > max_side:
                    raise InvalidImage(f"Изображение слишком большое (максимум {max_side}x{max_side} пикселей).")
                image.load()  # full decode: truncated or corrupt data fails here
                image = ImageOps.exif_transpose(image)  # bake in the rotation before dropping EXIF
                has_alpha = "A" in image.getbands() or "transparency" in image.info
                image = image.convert("RGBA" if has_alpha else "RGB")
                out = io.BytesIO()
                image.save(out, "WEBP", quality=88, method=4)  # animations keep their first frame
    except InvalidImage:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        # UnidentifiedImageError (not JPEG/PNG/WebP, e.g. SVG) is an OSError too.
        raise InvalidImage("Допустимы только изображения JPEG, PNG или WebP.")
    return ContentFile(out.getvalue(), name="upload.webp")


def delete_file(name):
    """Remove a stored file; a missing file or a storage error never fails the request."""
    if not name:
        return
    try:
        default_storage.delete(name)
    except OSError:
        logger.exception("Could not delete media file %s", name)
