"""Stage F: AI 主動搜尋全台競賽單元測試。"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from ai.config import AIConfig
from ai.mock_provider import MockAIProvider
from discovery.discover import DiscoveryPipeline
from discovery.query_builder import build_queries, to_minguo_year
from discovery.search_provider import MockSearchProvider, SearchResult
from discovery.source_registry import SourceRegistry
from discovery.source_validator import SourceValidator, classify_authority


def test_query_builder_supports_minguo_and_western_years():
    assert to_minguo_year(2026) == 115
    queries = build_queries(year=2026, levels=["國中", "高職"], categories=["全國技藝競賽"], departments=["電子科"])
    assert any("115年" in q for q in queries)
    assert any("2026" in q for q in queries)
    assert any("電子科" in q for q in queries)


def test_classify_authority_official_vs_third_party():
    assert classify_authority("https://sci-me.k12ea.gov.tw/Contest") == "official"
    assert classify_authority("https://apcs.csie.ntnu.edu.tw/news") == "official"
    assert classify_authority("https://blog.example.com/list") == "third_party"


def test_discovery_pipeline_deduplicates_and_survives_errors(tmp_path: Path):
    ai_provider = MockAIProvider(AIConfig(cache_enabled=False))
    registry = SourceRegistry(tmp_path / "registry.json")
    validator = SourceValidator(min_delay_seconds=2.0)

    class MixedSearchProvider(MockSearchProvider):
        def search(self, query: str, num_results: int = 5) -> list[SearchResult]:
            if "失敗" in query:
                raise RuntimeError("模擬單一查詢失敗")
            return super().search(query, num_results)

    pipeline = DiscoveryPipeline(
        search_provider=MixedSearchProvider(),
        ai_provider=ai_provider,
        validator=validator,
        registry=registry,
        check_robots=True,
    )

    with patch.object(validator, "can_fetch", side_effect=[
        (True, None),
        (False, "robots.txt 禁止爬取"),
        (True, None),
    ]):
        report = pipeline.run(year=2026, max_queries=2, per_query_results=3)

    assert report.queries_run == 2
    assert len(report.accepted_candidates) == 2
    assert any("robots.txt" in e["error"] for e in report.errors)
    assert (tmp_path / "registry.json").exists()
    # 確認第三方來源標記正確
    third_party = [c for c in report.accepted_candidates if not c["is_official_source"]]
    assert len(third_party) == 1
    assert third_party[0]["admission_tier"] != "A"
