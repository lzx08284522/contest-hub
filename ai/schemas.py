"""Contest Hub AI 結構化輸出 Schema 定義。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    def to_dict(self) -> dict[str, int]:
        return asdict(self)


@dataclass
class AIResponse:
    text: str
    data: dict[str, Any] | list[Any] | None = None
    provider: str = "mock"
    model: str = "mock"
    cached: bool = False
    usage: TokenUsage = field(default_factory=TokenUsage)

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "data": self.data,
            "provider": self.provider,
            "model": self.model,
            "cached": self.cached,
            "usage": self.usage.to_dict(),
        }


CONTEST_ANALYSIS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "title",
        "organizer",
        "year",
        "level",
        "eligibility",
        "category",
        "registration_start",
        "deadline",
        "submission_deadline",
        "preliminary_date",
        "semifinal_date",
        "final_date",
        "location",
        "fee",
        "team_type",
        "related_departments",
        "related_university_majors",
        "admission_tier",
        "admission_basis",
        "admission",
        "official_url",
        "registration_url",
        "evidence",
        "verification_status",
    ],
}

PORTFOLIO_CONTENT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "title",
        "subtitle",
        "summary",
        "process",
        "outcomes",
        "reflection",
        "photo_captions",
        "layout_suggestion",
    ],
}
