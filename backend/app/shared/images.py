import io
import uuid
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.exceptions import RuleViolationError

ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP")
MAX_PIXELS = 40_000_000
PHOTO_SIZE = (512, 512)


def save_photo(data: bytes, directory: Path) -> str:
    """Re-encode an uploaded image and return the generated file name.

    Re-encoding drops EXIF (GPS) data and anything hidden in the original file; the stored name
    never contains user input.
    """
    try:
        with Image.open(io.BytesIO(data), formats=ALLOWED_FORMATS) as image:
            if image.width * image.height > MAX_PIXELS:
                raise RuleViolationError("Rasm o'lchami juda katta", code="image_too_large")
            photo = ImageOps.exif_transpose(image).convert("RGB")
            photo.thumbnail(PHOTO_SIZE)
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as exc:
        raise RuleViolationError("Faqat JPEG, PNG yoki WEBP rasm yuklang", code="invalid_image") from exc
    directory.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    photo.save(directory / name, "JPEG", quality=85)
    return name
