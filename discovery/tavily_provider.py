"""L4: Tavily 真實搜尋 Provider（預設 basic 模式、24 小時快取與零付費預算控管）。"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import requests

from ai.budget import APIBudgetManager
from discovery.search_provider import SearchProvider, SearchResult


class TavilySearchProvider(SearchProvider):
    """透過 Tavily REST API 執行 basic 搜尋，內建 24 小時檔案快取與額度控管。"""

    ENDPOINT = "https://api.tavily.com/search"

    def __init__(
        self,
        api_key: str,
        budget: APIBudgetManager | None = None,
        cache_dir: Path | None = None,
        cache_hours: int | None = None,
        timeout: int = 20,
    ) -> None:
        self.api_key = api_key.strip()
        self.budget = budget or APIBudgetManager()
        self.cache_dir = cache_dir or Path(os.getenv("AI_CACHE_DIR", ".ai_cache")) / "tavily"
        self.cache_hours = cache_hours if cache_hours is not None else int(os.getenv("TAVILY_CACHE_HOURS", "24"))
        self.timeout = timeout

    def _cache_path(self, query: str, num_results: int) -> Path:
        key = hashlib.sha256(f"basic|{num_results}|{query}".encode("utf-8")).hexdigest()
        return self.cache_dir / f"{key}.json"

    def _read_cache(self, path: Path) -> list[SearchResult] | None:
        if not path.exists():
            return None
        try:
            age_seconds = time.time() - path.stat().st_mtime
            if age_seconds > self.cache_hours * 3600:
                return None
            raw = json.loads(path.read_text(encoding="utf-8"))
            self.budget.record_cache_hit()
            return [SearchResult(**item) for item in raw]
        except Exception:
            return None

    def _write_cache(self, path: Path, results: list[SearchResult]) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps([r.to_dict() for r in results], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def search(self, query: str, num_results: int = 5) -> list[SearchResult]:
        cpath = self._cache_path(query, num_results)
        if cached := self._read_cache(cpath):
            return cached

        self.budget.check_tavily(credits=1)
        try:
            resp = requests.post(
                self.ENDPOINT,
                json={
                    "api_key": self.api_key,
                    "query": query,
                    "search_depth": "basic",
                    "max_results": min(max(1, num_results), 10),
                    "include_answer": False,
                },
                timeout=self.timeout,
            )
            resp.raise_for_status()
            body = resp.json()
            items = body.get("results") or []
            results = [
                SearchResult(
                    title=(item.get("title") or "").strip(),
                    url=(item.get("url") or "").strip(),
                    snippet=(item.get("content") or "").strip(),
                    query=query,
                    source_provider="tavily",
                )
                for item in items
                if item.get("url")
            ]
            self.budget.record_tavily(credits=1)
            self._write_cache(cpath, results)
            return results
        except Exception:
            self.budget.record_error()
            raise
