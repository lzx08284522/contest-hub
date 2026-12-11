"""AI Provider 抽象介面、快取、頻率限制、Token 統計與工廠函式。"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from abc import ABC, abstractmethod
from collections import deque
from pathlib import Path
from typing import Any

from ai.config import AIConfig
from ai.schemas import AIResponse, TokenUsage


class RateLimiter:
    """簡易滑動視窗 RPM 限流器。"""

    def __init__(self, max_per_minute: int = 15) -> None:
        self.max_per_minute = max(1, max_per_minute)
        self._timestamps: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        with self._lock:
            now = time.monotonic()
            while self._timestamps and now - self._timestamps[0] >= 60.0:
                self._timestamps.popleft()
            if len(self._timestamps) >= self.max_per_minute:
                sleep_for = 60.0 - (now - self._timestamps[0]) + 0.05
                if sleep_for > 0:
                    time.sleep(min(sleep_for, 5.0))
            self._timestamps.append(time.monotonic())


class DiskCache:
    """以 SHA-256 為鍵的簡易 JSON 檔案快取。"""

    def __init__(self, cache_dir: Path, enabled: bool = True) -> None:
        self.cache_dir = Path(cache_dir)
        self.enabled = enabled

    def _path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.json"

    @staticmethod
    def make_key(parts: list[Any]) -> str:
        raw = json.dumps(parts, ensure_ascii=False, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, key: str) -> AIResponse | None:
        if not self.enabled:
            return None
        path = self._path(key)
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            usage = TokenUsage(**payload.get("usage", {}))
            return AIResponse(
                text=payload.get("text", ""),
                data=payload.get("data"),
                provider=payload.get("provider", "cache"),
                model=payload.get("model", "cache"),
                cached=True,
                usage=usage,
            )
        except Exception:
            return None

    def set(self, key: str, response: AIResponse) -> None:
        if not self.enabled:
            return
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._path(key).write_text(
            json.dumps(response.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


class AIProvider(ABC):
    """AI Provider 抽象基底類別。"""

    def __init__(self, config: AIConfig | None = None) -> None:
        self.config = config or AIConfig.from_env()
        self.cache = DiskCache(self.config.cache_dir, enabled=self.config.cache_enabled)
        self.rate_limiter = RateLimiter(self.config.rate_limit_rpm)
        self.total_usage = TokenUsage()
        self.call_count = 0

    def _record_usage(self, usage: TokenUsage) -> None:
        self.total_usage.prompt_tokens += usage.prompt_tokens
        self.total_usage.completion_tokens += usage.completion_tokens
        self.total_usage.total_tokens += usage.total_tokens
        self.call_count += 1

    @abstractmethod
    def generate_text(self, prompt: str, system_prompt: str = "") -> AIResponse:
        raise NotImplementedError

    @abstractmethod
    def generate_json(
        self,
        prompt: str,
        system_prompt: str = "",
        schema: dict[str, Any] | None = None,
    ) -> AIResponse:
        raise NotImplementedError

    @abstractmethod
    def analyze_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/jpeg",
        prompt: str = "",
        system_prompt: str = "",
    ) -> AIResponse:
        raise NotImplementedError

    @abstractmethod
    def analyze_pdf(
        self,
        pdf_bytes: bytes,
        prompt: str = "",
        system_prompt: str = "",
    ) -> AIResponse:
        raise NotImplementedError


def get_ai_provider(config: AIConfig | None = None) -> AIProvider:
    cfg = config or AIConfig.from_env()
    if cfg.enabled and cfg.provider == "gemini" and cfg.gemini_api_key:
        from ai.gemini_provider import GeminiAIProvider

        return GeminiAIProvider(cfg)
    from ai.mock_provider import MockAIProvider

    return MockAIProvider(cfg)
