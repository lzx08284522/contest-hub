"""學習歷程內容生成模組（嚴格依據真實心得與照片，不虛構獎項與經歷）。"""

from __future__ import annotations

from typing import Any

from ai.prompts import PORTFOLIO_GENERATION_SYSTEM_PROMPT, build_portfolio_prompt
from ai.provider import AIProvider, get_ai_provider


def generate_portfolio_content(
    reflection_text: str,
    image_descriptions: list[dict[str, Any]],
    metadata: dict[str, Any] | None = None,
    ai_provider: AIProvider | None = None,
) -> dict[str, Any]:
    """呼叫 AI 產生結構化學習歷程 JSON。"""
    provider = ai_provider or get_ai_provider()
    meta = metadata or {}
    if provider.provider_name == "mock":
        return original_content(reflection_text, len(image_descriptions), meta)
    prompt = build_portfolio_prompt(reflection_text, image_descriptions, meta)
    resp = provider.generate_json(prompt, system_prompt=PORTFOLIO_GENERATION_SYSTEM_PROMPT)
    data = dict(resp.data or {}) if isinstance(resp.data, dict) else {}

    title = meta.get("activity_name") or data.get("title") or "學習歷程活動紀錄"
    captions = data.get("photo_captions") or [d.get("caption", "") for d in image_descriptions]

    return {
        "title": title,
        "subtitle": data.get("subtitle") or "活動實作與反思紀錄",
        "author": meta.get("student_name") or "",
        "school": meta.get("school") or "",
        "department": meta.get("department") or "",
        "summary": data.get("summary") or reflection_text[:200],
        "process": data.get("process") or reflection_text,
        "outcomes": data.get("outcomes") or "",
        "reflection": data.get("reflection") or reflection_text,
        "photo_captions": captions,
        "layout_suggestion": meta.get("style") or data.get("layout_suggestion") or "tech",
    }


def original_content(reflection_text, photo_count, meta):
    """Preserve user input when generation is disabled or unavailable."""
    return dict(title=meta.get("activity_name") or "活動心得", subtitle="原文整理",
                    author=meta.get("student_name", ""), school=meta.get("school", ""),
                    department=meta.get("department", ""), summary="", process="", outcomes="",
                    reflection=reflection_text, photo_captions=[f"照片 {n+1}" for n in range(photo_count)],
                    layout_suggestion=meta.get("style") or "tech")
