"""L3 & L4: API Budget Manager 與 Tavily Search Provider 單元測試。"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from ai.budget import APIBudgetManager, BudgetExceededError
from discovery.tavily_provider import TavilySearchProvider


def test_budget_manager_enforces_daily_and_task_limits(tmp_path: Path):
    bm = APIBudgetManager(
        state_path=tmp_path / "budget.json",
        tavily_daily_limit=2,
        tavily_monthly_limit=10,
        gemini_daily_limit=3,
        gemini_task_limit=2,
    )
    bm.check_tavily(1)
    bm.record_tavily(1)
    bm.check_tavily(1)
    bm.record_tavily(1)
    with pytest.raises(BudgetExceededError):
        bm.check_tavily(1)

    bm.check_gemini()
    bm.record_gemini(100, 50)
    bm.check_gemini()
    bm.record_gemini(100, 50)
    with pytest.raises(BudgetExceededError):
        bm.check_gemini()

    summary = bm.summary()
    assert summary["tavily_daily_searches"] == 2
    assert summary["gemini_prompt_tokens"] == 200


def test_tavily_provider_uses_basic_mode_cache_and_budget(tmp_path: Path):
    bm = APIBudgetManager(state_path=tmp_path / "budget.json", tavily_daily_limit=5)
    provider = TavilySearchProvider(
        api_key="fake-tavily-key",
        budget=bm,
        cache_dir=tmp_path / "tcache",
        cache_hours=24,
    )

    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {
        "results": [
            {
                "title": "115年全國技藝競賽",
                "url": "https://sci-me.k12ea.gov.tw/news/1",
                "content": "官方簡章公告",
            }
        ]
    }

    with patch("discovery.tavily_provider.requests.post", return_value=mock_resp) as mock_post:
        r1 = provider.search("115年 全國技藝競賽", num_results=3)
        assert len(r1) == 1
        assert r1[0].source_provider == "tavily"
        assert mock_post.call_count == 1
        assert mock_post.call_args.kwargs["json"]["search_depth"] == "basic"

        # 第二次查詢應命中 24h 快取，不再消耗點數
        r2 = provider.search("115年 全國技藝競賽", num_results=3)
        assert len(r2) == 1
        assert mock_post.call_count == 1
        assert bm.summary()["tavily_daily_searches"] == 1
        assert bm.summary()["cache_hits"] == 1

def test_attempts_share_limits_across_instances(tmp_path):
    import pytest
    from ai.budget import APIBudgetManager, BudgetExceededError
    path = tmp_path / "state.json"
    first, second = [APIBudgetManager(path, gemini_daily_limit=1, tavily_daily_limit=1)
                     for _ in range(2)]
    for service in ("gemini", "tavily"):
        first.reserve(service)
        second.record_error()
        with pytest.raises(BudgetExceededError):
            second.reserve(service)
