"""Validate, resize and re-encode uploads without EXIF metadata."""
import io

from PIL import Image, ImageOps


def optimize_image(image_bytes: bytes, max_width: int = 1600, quality: int = 80) -> tuple[bytes, str]:
    if not image_bytes or len(image_bytes) > 6 * 1024 * 1024:
        raise ValueError("invalid image size")
    try:
        with Image.open(io.BytesIO(image_bytes), formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > 16_000_000 or getattr(image, "is_animated", False):
                raise ValueError("invalid image dimensions")
            image.thumbnail((max_width, max_width))
            clean = ImageOps.exif_transpose(image).convert("RGB")
            out = io.BytesIO()
            clean.save(out, format="JPEG", quality=quality, optimize=True)
            return out.getvalue(), "image/jpeg"
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("invalid image") from exc
