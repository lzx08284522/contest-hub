"""合法搜尋 API Provider（不假設一般 LLM 內建網路搜尋）。"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from typing import Any

import requests


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str = ""
    query: str = ""
    source_provider: str = "mock"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class SearchProvider(ABC):
    @abstractmethod
    def search(self, query: str, num_results: int = 5) -> list[SearchResult]:
        raise NotImplementedError


class MockSearchProvider(SearchProvider):
    """離線開發與測試用 Mock 搜尋來源。"""

    def search(self, query: str, num_results: int = 5) -> list[SearchResult]:
        samples = [
            SearchResult(
                title="115學年度全國高級中等學校技藝競賽簡章公告",
                url="https://sci-me.k12ea.gov.tw/Contest/ContestAnnounList?c_class=1",
                snippet="教育部國教署主辦，涵蓋電子、電機、資訊等職種，報名截止日依簡章公告。",
                query=query,
                source_provider="mock",
            ),
            SearchResult(
                title="2026 全國中小學科學展覽會官方資訊",
                url="https://twsf.ntsec.gov.tw/News.aspx?lang=1",
                snippet="國立臺灣科學教育館主辦，國中組與高級中等學校組科學展覽。",
                query=query,
                source_provider="mock",
            ),
            SearchResult(
                title="民間整理：高中職熱門競賽懶人包",
                url="https://blog.example.com/tw-contests-summary",
                snippet="第三方部落格彙整多項競賽，需以官方簡章為準。",
                query=query,
                source_provider="mock",
            ),
        ]
        return samples[: max(1, num_results)]


class GoogleCSESearchProvider(SearchProvider):
    """使用合法 Google Custom Search JSON API。"""

    ENDPOINT = "https://www.googleapis.com/customsearch/v1"

    def __init__(self, api_key: str, cx: str, timeout: int = 15) -> None:
        self.api_key = api_key
        self.cx = cx
        self.timeout = timeout

    def search(self, query: str, num_results: int = 5) -> list[SearchResult]:
        resp = requests.get(
            self.ENDPOINT,
            params={
                "key": self.api_key,
                "cx": self.cx,
                "q": query,
                "num": min(max(1, num_results), 10),
                "lr": "lang_zh-TW",
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        items = resp.json().get("items") or []
        return [
            SearchResult(
                title=item.get("title", "").strip(),
                url=item.get("link", "").strip(),
                snippet=item.get("snippet", "").strip(),
                query=query,
                source_provider="google_cse",
            )
            for item in items
            if item.get("link")
        ]


def get_search_provider() -> SearchProvider:
    try:
        from dotenv import load_dotenv

        load_dotenv(override=False)
    except Exception:
        pass
    mode = os.getenv("SEARCH_PROVIDER", "mock").strip().lower()
    tavily_key = os.getenv("TAVILY_API_KEY", "").strip()
    if mode == "tavily" and tavily_key:
        from discovery.tavily_provider import TavilySearchProvider

        return TavilySearchProvider(tavily_key)

    cse_key = os.getenv("GOOGLE_CSE_API_KEY", "").strip()
    cse_cx = os.getenv("GOOGLE_CSE_CX", "").strip()
    if mode == "google_cse" and cse_key and cse_cx:
        return GoogleCSESearchProvider(cse_key, cse_cx)
    return MockSearchProvider()
