"""照片多模態分析模組（透過 AIProvider 分析上傳照片並產生客觀圖說）。"""

from __future__ import annotations

from typing import Any

from ai.prompts import IMAGE_ANALYSIS_SYSTEM_PROMPT
from ai.provider import AIProvider, get_ai_provider


def analyze_photos(
    photos: list[dict[str, Any]],
    ai_provider: AIProvider | None = None,
) -> list[dict[str, Any]]:
    """分析多張照片，回傳每張照片的客觀描述、圖說與標籤。"""
    provider = ai_provider or get_ai_provider()
    results: list[dict[str, Any]] = []
    for idx, photo in enumerate(photos, start=1):
        raw_bytes: bytes = photo.get("bytes", b"")
        mime_type: str = photo.get("mime_type", "image/jpeg")
        filename: str = photo.get("filename", f"photo_{idx}.jpg")
        resp = provider.analyze_image(
            raw_bytes,
            mime_type=mime_type,
            prompt=f"檔名：{filename}，請客觀描述照片內容並提供繁體中文圖說。",
            system_prompt=IMAGE_ANALYSIS_SYSTEM_PROMPT,
        )
        data = resp.data if isinstance(resp.data, dict) else {}
        results.append(
            {
                "index": idx,
                "filename": filename,
                "description": data.get("description", "活動實作紀錄照片"),
                "caption": data.get("caption", f"圖 {idx}：活動紀錄"),
                "tags": data.get("tags", []),
            }
        )
    return results
