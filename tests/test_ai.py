"""Stage E: AI 核心引擎單元測試。"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from ai.config import AIConfig
from ai.gemini_provider import GeminiAIProvider
from ai.mock_provider import MockAIProvider
from ai.prompts import CONTEST_ANALYSIS_SYSTEM_PROMPT, PORTFOLIO_GENERATION_SYSTEM_PROMPT
from ai.provider import get_ai_provider


def test_config_falls_back_to_mock_without_api_key(monkeypatch):
    monkeypatch.setenv("AI_ENABLED", "true")
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    cfg = AIConfig.from_env()
    assert cfg.provider == "mock"
    provider = get_ai_provider(cfg)
    assert isinstance(provider, MockAIProvider)


def test_mock_provider_text_json_image_pdf_and_cache(tmp_path: Path):
    cfg = AIConfig(enabled=True, provider="mock", cache_enabled=True, cache_dir=tmp_path / "cache")
    provider = get_ai_provider(cfg)

    r1 = provider.generate_text("測試文字")
    assert r1.provider == "mock"
    assert r1.cached is False
    assert r1.usage.total_tokens > 0

    r2 = provider.generate_text("測試文字")
    assert r2.cached is True

    rj = provider.generate_json(
        "全國專題競賽\n報名截止日期：2027-03-20",
        system_prompt=CONTEST_ANALYSIS_SYSTEM_PROMPT,
    )
    assert isinstance(rj.data, dict)
    assert rj.data["deadline"] == "2027-03-20"
    assert rj.data["admission_tier"] == "D"

    rp = provider.generate_json("心得內容", system_prompt=PORTFOLIO_GENERATION_SYSTEM_PROMPT)
    assert "title" in rp.data and "reflection" in rp.data

    ri = provider.analyze_image(b"\xff\xd8\xff\xe0fakejpeg", mime_type="image/jpeg")
    assert "caption" in ri.data

    rpdf = provider.analyze_pdf(b"%PDF-1.4 fake pdf", prompt="簡章內容")
    assert isinstance(rpdf.data, dict)
    assert provider.call_count >= 5


def test_gemini_provider_mocked_http_json_and_token_usage(tmp_path: Path):
    cfg = AIConfig(
        enabled=True,
        provider="gemini",
        gemini_api_key="fake-test-key",
        gemini_model="gemini-2.5-flash",
        cache_enabled=True,
        cache_dir=tmp_path / "gcache",
        max_retries=2,
    )
    provider = GeminiAIProvider(cfg)

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "candidates": [
            {"content": {"parts": [{"text": '{"title": "測試競賽", "deadline": "2027-05-01"}'}]}}
        ],
        "usageMetadata": {
            "promptTokenCount": 100,
            "candidatesTokenCount": 50,
            "totalTokenCount": 150,
        },
    }
    mock_resp.raise_for_status.return_value = None

    with patch("ai.gemini_provider.requests.post", return_value=mock_resp) as mock_post:
        res = provider.generate_json("測試提示詞", system_prompt="系統提示")
        assert res.provider == "gemini"
        assert res.data == {"title": "測試競賽", "deadline": "2027-05-01"}
        assert res.usage.total_tokens == 150
        assert mock_post.call_count == 1

        # 第二次應命中快取，不重送 HTTP
        res_cached = provider.generate_json("測試提示詞", system_prompt="系統提示")
        assert res_cached.cached is True
        assert mock_post.call_count == 1

def test_permanent_error_stops_after_one_attempt(tmp_path):
    import pytest
    import requests
    provider = GeminiAIProvider(AIConfig(provider="gemini", gemini_api_key="fixture",
                                        cache_dir=tmp_path, cache_enabled=False, max_retries=3))
    response = requests.Response()
    response.status_code = 402
    with patch("ai.gemini_provider.requests.post", return_value=response) as post:
        with pytest.raises(RuntimeError):
            provider.generate_json("test")
        assert post.call_count == 1
        assert provider.budget.state["gemini_daily_calls"] == 1
