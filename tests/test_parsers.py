"""Stage G: HTML/PDF 簡章解析、混合分析、DB Migration 與去重測試。"""

from __future__ import annotations

import db
from ai.config import AIConfig
from ai.mock_provider import MockAIProvider
from parsers.contest_analyzer import ContestAnalyzer, deduplicate_contests
from parsers.html_parser import parse_announcement_html, parse_taiwan_date
from parsers.pdf_parser import parse_pdf_brochure


def test_parse_taiwan_date_minguo_and_western():
    assert parse_taiwan_date("115年3月15日") == "2026-03-15"
    assert parse_taiwan_date("116/01/05") == "2027-01-05"
    assert parse_taiwan_date("2027-04-20") == "2027-04-20"
    assert parse_taiwan_date("無效日期") is None


def test_parse_html_extracts_stages_table_and_pdf_links():
    html = """
    <html><head><title>競賽公告</title></head><body>
      <h1>115學年度全國高級中等學校工業類技藝競賽</h1>
      <p>公告發布日期：115年1月10日</p>
      <table>
        <tr><th>報名開始</th><td>115年9月1日</td></tr>
        <tr><th>報名截止</th><td>115年9月25日</td></tr>
        <tr><th>決賽日期</th><td>115年11月20日</td></tr>
      </table>
      <a href="/files/brochure.pdf">下載簡章</a>
    </body></html>
    """
    parsed = parse_announcement_html(html, base_url="https://sci-me.k12ea.gov.tw/")
    assert parsed["stages"]["registration_start"] == "2026-09-01"
    assert parsed["stages"]["deadline"] == "2026-09-25"
    assert parsed["stages"]["final_date"] == "2026-11-20"
    assert parsed["pdf_links"] == ["https://sci-me.k12ea.gov.tw/files/brochure.pdf"]


def test_hybrid_analyzer_rule_fallback_and_tier_guard():
    analyzer = ContestAnalyzer(ai_provider=MockAIProvider(AIConfig(cache_enabled=False)))
    result = analyzer.analyze(
        "115年全國高級中等學校工業類技藝競賽\n報名截止：115年9月25日",
        source_url="https://sci-me.k12ea.gov.tw/news/1",
    )
    assert result["deadline"] == "2026-09-25"
    assert result["level"] == "高職"
    assert result["admission_tier"] in {"A", "B", "C", "D"}


def test_deduplicate_contests_preserves_manual_priority():
    items = [
        {
            "title": "全國專題實作競賽",
            "organizer": "教育部",
            "year": 2026,
            "url": "https://a.edu.tw/1",
            "deadline": "2026-03-01",
            "deadline_source": "auto",
        },
        {
            "title": "全國專題實作競賽",
            "organizer": "教育部",
            "year": 2026,
            "url": "https://b.edu.tw/1",
            "deadline": "2026-03-15",
            "deadline_source": "manual",
        },
    ]
    deduped = deduplicate_contests(items)
    assert len(deduped) == 1
    assert deduped[0]["deadline"] == "2026-03-15"
    assert deduped[0]["deadline_source"] == "manual"


def test_scanned_pdf_fallback_uses_ai_provider():
    ai = MockAIProvider(AIConfig(cache_enabled=False))
    res = parse_pdf_brochure(b"%PDF-1.4 scanned-image-only", ai_provider=ai, source_url="https://example.edu.tw/a.pdf")
    assert res["mode"] == "ai_pdf_fallback"
    assert isinstance(res["data"], dict)


def test_db_migration_adds_stage_g_columns(temp_db):
    with db.conn() as c:
        cols = {r["name"] for r in c.execute("PRAGMA table_info(contests)").fetchall()}
    for required in ("admission_tier", "registration_start", "preliminary_date", "final_date", "verification_status"):
        assert required in cols
