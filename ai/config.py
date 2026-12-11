"""Contest Hub AI 核心引擎設定模組。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class AIConfig:
    enabled: bool = True
    provider: str = "mock"  # "gemini" | "mock"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"
    timeout_seconds: int = 30
    max_retries: int = 3
    rate_limit_rpm: int = 15
    cache_enabled: bool = True
    cache_dir: Path = Path(".ai_cache")

    @classmethod
    def from_env(cls) -> "AIConfig":
        try:
            from dotenv import load_dotenv

            load_dotenv(override=False)
        except Exception:
            pass
        enabled = _parse_bool(os.getenv("AI_ENABLED"), default=True)
        gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
        raw_provider = os.getenv("AI_PROVIDER", "").strip().lower()

        if not raw_provider:
            provider = "gemini" if (enabled and gemini_api_key) else "mock"
        else:
            provider = raw_provider

        if provider == "gemini" and not gemini_api_key:
            provider = "mock"

        return cls(
            enabled=enabled,
            provider=provider,
            gemini_api_key=gemini_api_key,
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-flash-latest").strip() or "gemini-flash-latest",
            timeout_seconds=max(5, int(os.getenv("AI_TIMEOUT_SECONDS", "30"))),
            max_retries=max(1, int(os.getenv("AI_MAX_RETRIES", "3"))),
            rate_limit_rpm=max(1, int(os.getenv("AI_RATE_LIMIT_RPM", "15"))),
            cache_enabled=_parse_bool(os.getenv("AI_CACHE_ENABLED"), default=True),
            cache_dir=Path(os.getenv("AI_CACHE_DIR", ".ai_cache")),
        )
