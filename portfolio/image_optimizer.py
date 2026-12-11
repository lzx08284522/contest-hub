"""圖片最佳化模組（使用 Pillow 縮放與壓縮；未安裝 Pillow 時原樣回傳）。"""

from __future__ import annotations

import io


def optimize_image(
    image_bytes: bytes,
    max_width: int = 1600,
    quality: int = 80,
) -> tuple[bytes, str]:
    """將圖片縮放並壓縮為 JPEG，回傳 (bytes, mime_type)。"""
    if not image_bytes:
        return b"", "image/jpeg"
    try:
        from PIL import Image  # type: ignore

        with Image.open(io.BytesIO(image_bytes)) as img:
            img = img.convert("RGB")
            if img.width > max_width:
                ratio = max_width / float(img.width)
                img = img.resize((max_width, max(1, int(img.height * ratio))))
            out = io.BytesIO()
            img.save(out, format="JPEG", quality=quality, optimize=True)
            return out.getvalue(), "image/jpeg"
    except Exception:
        return image_bytes, "image/jpeg"
