"""AI 主動搜尋全台競賽管線（產生關鍵字 -> 搜尋 -> 驗證 -> AI 分析 -> 去重）。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any
from urllib.parse import urlparse

from ai.prompts import CONTEST_ANALYSIS_SYSTEM_PROMPT, build_contest_analysis_prompt
from ai.provider import AIProvider, get_ai_provider
from discovery.query_builder import build_queries
from discovery.search_provider import SearchProvider, SearchResult, get_search_provider
from discovery.source_registry import DiscoveredSource, SourceRegistry
from discovery.source_validator import SourceValidator, classify_authority


@dataclass
class DiscoveryReport:
    queries_run: int = 0
    raw_results: int = 0
    accepted_candidates: list[dict[str, Any]] = field(default_factory=list)
    errors: list[dict[str, str]] = field(default_factory=list)
    disclaimer: str = "AI 主動搜尋結果僅供參考，無法保證涵蓋全台所有競賽，請以主辦單位官方簡章為準。"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class DiscoveryPipeline:
    """混合式競賽探索管線，單一來源失敗不中斷整體流程。"""

    def __init__(
        self,
        search_provider: SearchProvider | None = None,
        ai_provider: AIProvider | None = None,
        validator: SourceValidator | None = None,
        registry: SourceRegistry | None = None,
        check_robots: bool = True,
    ) -> None:
        self.search_provider = search_provider or get_search_provider()
        self.ai_provider = ai_provider or get_ai_provider()
        self.validator = validator or SourceValidator(min_delay_seconds=2.0)
        self.registry = registry or SourceRegistry()
        self.check_robots = check_robots

    def run(
        self,
        year: int | None = None,
        levels: list[str] | None = None,
        categories: list[str] | None = None,
        departments: list[str] | None = None,
        max_queries: int = 6,
        per_query_results: int = 5,
    ) -> DiscoveryReport:
        queries = build_queries(
            year=year,
            levels=levels,
            categories=categories,
            departments=departments,
            max_queries=max_queries,
        )
        report = DiscoveryReport(queries_run=len(queries))
        seen_urls: set[str] = set()

        for q in queries:
            try:
                results: list[SearchResult] = self.search_provider.search(q, num_results=per_query_results)
            except Exception as exc:
                report.errors.append({"query": q, "error": str(exc)})
                continue

            for item in results:
                report.raw_results += 1
                url = item.url.strip()
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)

                domain = (urlparse(url).hostname or "").lower()
                authority = classify_authority(url)

                if self.check_robots:
                    allowed, reason = self.validator.can_fetch(url)
                    if not allowed:
                        self.registry.record_error(url, domain, item.title, reason or "blocked", authority)
                        report.errors.append({"url": url, "error": reason or "blocked"})
                        continue

                self.registry.register(
                    DiscoveredSource(
                        url=url,
                        domain=domain,
                        title=item.title,
                        authority=authority,
                        robots_allowed=True,
                        status="discovered",
                    )
                )

                try:
                    prompt = build_contest_analysis_prompt(
                        f"{item.title}\n{item.snippet}", source_url=url
                    )
                    ai_res = self.ai_provider.generate_json(
                        prompt, system_prompt=CONTEST_ANALYSIS_SYSTEM_PROMPT
                    )
                    candidate = dict(ai_res.data or {})
                    candidate["url"] = url
                    candidate["authority"] = authority
                    candidate["is_official_source"] = authority == "official"
                    if authority != "official" and candidate.get("admission_tier") == "A":
                        # 第三方網站不得作為正式升學採計的唯一依據
                        candidate["admission_tier"] = "D"
                        candidate["admission_basis"] = "第三方來源，須以官方簡章為準"
                    report.accepted_candidates.append(candidate)
                except Exception as exc:
                    self.registry.record_error(url, domain, item.title, str(exc), authority)
                    report.errors.append({"url": url, "error": str(exc)})

        self.registry.save()
        return report


def run_discovery(**kwargs: Any) -> DiscoveryReport:
    return DiscoveryPipeline(**kwargs).run()
