import mimetypes
import uuid
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.http import FileResponse, Http404, HttpResponse
from django.utils.deconstruct import deconstructible
from PIL import Image, ImageOps

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".webm"}


@deconstructible
class RandomName:
    """Fayl nomida shaxsiy ma'lumot qolmasligi uchun tasodifiy nom beradi."""

    def __init__(self, folder):
        self.folder = folder

    def __call__(self, instance, filename):
        return f"{self.folder}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


def clean_image(upload):
    """Rasmni tekshiradi va qayta kodlaydi (EXIF/GPS ma'lumotlari o'chadi)."""
    if upload.size > settings.MAX_IMAGE_MB * 1024 * 1024:
        raise ValidationError(f"Rasm hajmi {settings.MAX_IMAGE_MB} MB dan oshmasin.")
    extension = Path(upload.name).suffix.lower()
    if extension not in IMAGE_EXTENSIONS:
        raise ValidationError("Faqat JPG, PNG yoki WEBP rasm yuklang.")
    try:
        upload.seek(0)
        image = Image.open(upload)
        if image.format not in {"JPEG", "PNG", "WEBP"}:
            raise ValidationError("Rasm formati qo'llab-quvvatlanmaydi.")
        image = ImageOps.exif_transpose(image)
        image.thumbnail((1600, 1600))
        output = BytesIO()
        fmt = {".png": "PNG", ".webp": "WEBP"}.get(extension, "JPEG")
        if fmt == "JPEG":
            image = image.convert("RGB")
        clean = Image.new(image.mode, image.size)
        if image.mode == "P":
            clean.putpalette(image.getpalette())
        clean.paste(image)
        clean.save(output, fmt)
    except ValidationError:
        raise
    except Exception as error:
        raise ValidationError("Fayl buzilgan yoki rasm emas.") from error
    return ContentFile(output.getvalue(), name=Path(upload.name).name)


def validate_video(upload):
    if upload.size > settings.MAX_VIDEO_MB * 1024 * 1024:
        raise ValidationError(f"Video hajmi {settings.MAX_VIDEO_MB} MB dan oshmasin.")
    extension = Path(upload.name).suffix.lower()
    upload.seek(0)
    head = upload.read(16)
    upload.seek(0)
    is_mp4 = extension == ".mp4" and head[4:8] == b"ftyp"
    is_webm = extension == ".webm" and head[:4] == b"\x1a\x45\xdf\xa3"
    if not (is_mp4 or is_webm):
        raise ValidationError("Fayl haqiqiy MP4 yoki WEBM video emas.")
    return upload


def private_file_response(field_file):
    """Ruxsat tekshirilgandan keyin chaqiriladi."""
    if not field_file:
        raise Http404
    content_type = mimetypes.guess_type(field_file.name)[0] or "application/octet-stream"
    if settings.USE_X_ACCEL:
        response = HttpResponse(content_type=content_type)
        response["X-Accel-Redirect"] = f"/protected-media/{field_file.name}"
    else:
        try:
            response = FileResponse(field_file.open("rb"), content_type=content_type)
        except FileNotFoundError as error:
            raise Http404 from error
    response["Cache-Control"] = "private, max-age=300"
    return response
