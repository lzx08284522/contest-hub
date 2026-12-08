"""crawler.py 與 db.py 單元測試：日期解析、重複寫入（upsert）、robots.txt 與單一來源失敗容錯。"""

from types import SimpleNamespace

import requests

import crawler
import db


def test_parse_date_western_formats():
    assert crawler.parse_date("2026-12-31") == "2026-12-31"
    assert crawler.parse_date("2026/1/5") == "2026-01-05"
    assert crawler.parse_date("2026.11.09") == "2026-11-09"
    assert crawler.parse_date("報名截止：2027年3月15日止") == "2027-03-15"


def test_parse_date_minguo_formats():
    assert crawler.parse_date("115/12/31") == "2026-12-31"
    assert crawler.parse_date("115-12-03") == "2026-12-03"
    assert crawler.parse_date("116.1.5") == "2027-01-05"
    assert crawler.parse_date("民國116年3月9日") == "2027-03-09"


def test_parse_date_invalid_or_missing_returns_none():
    assert crawler.parse_date(None) is None
    assert crawler.parse_date("") is None
    assert crawler.parse_date("未公布日期") is None
    assert crawler.parse_date("115/02/30") is None
    assert crawler.parse_date("2026-13-01") is None


def test_upsert_deduplicate_and_update():
    row1 = crawler.make_row(
        title="全國技能競賽（舊）",
        url="https://example.com/skill-57",
        deadline="2027-03-01",
        organizer="勞動部",
        summary="舊摘要",
        source="測試來源",
    )
    assert db.upsert(row1) == "inserted"

    # 同一網址再次寫入應更新，不應新增第二筆
    row2 = crawler.make_row(
        title="全國技能競賽（新）",
        url="https://example.com/skill-57",
        deadline=None,  # 若新資料沒抓到截止日，保留原本人工或之前設定的截止日
        organizer="勞動部",
        summary="新摘要",
        source="測試來源",
    )
    assert db.upsert(row2) == "updated"

    with db.conn() as c:
        rows = c.execute("SELECT * FROM contests").fetchall()
    assert len(rows) == 1
    assert rows[0]["title"] == "全國技能競賽（新）"
    assert rows[0]["summary"] == "新摘要"
    assert rows[0]["deadline"] == "2027-03-01"


def test_crawl_respects_robots_disallow(monkeypatch):
    def fake_get(url, headers=None, timeout=10):
        assert url.endswith("/robots.txt")
        return SimpleNamespace(status_code=200, text="User-agent: *\nDisallow: /\n")

    monkeypatch.setattr(crawler.requests, "get", fake_get)
    assert crawler.allowed("https://blocked.example.com/news") is False

    res = crawler.crawl(
        {
            "name": "被禁止的網站",
            "url": "https://blocked.example.com/news",
            "item": "li",
            "title": "a",
            "link": "a",
        }
    )
    assert res["inserted"] == 0
    assert "不允許" in res["error"]


def test_crawl_all_survives_single_source_failure(monkeypatch):
    monkeypatch.setattr(crawler.time, "sleep", lambda _sec: None)

    def fake_get(url, headers=None, timeout=10):
        if "fail.example.com" in url:
            raise requests.exceptions.Timeout("timed out")
        if url.endswith("/robots.txt"):
            return SimpleNamespace(status_code=404, text="")
        html = """
        <ul class="list">
          <li>
            <a href="/contest/1">2027年全國高中職機器人競賽</a>
            <span class="date">116/04/10</span>
          </li>
        </ul>
        """
        return SimpleNamespace(
            status_code=200,
            text=html,
            encoding="utf-8",
            apparent_encoding="utf-8",
            raise_for_status=lambda: None,
        )

    monkeypatch.setattr(crawler.requests, "get", fake_get)

    results = crawler.crawl_all(
        [
            {"name": "失敗來源", "url": "https://fail.example.com/list", "item": "li", "title": "a", "link": "a"},
            {"name": "正常來源", "url": "https://ok.example.com/list", "item": "ul.list li", "title": "a", "link": "a", "date": "span.date", "organizer": "測試單位"},
        ]
    )
    assert len(results) == 2
    assert results[0]["error"] is not None
    assert results[1]["error"] is None
    assert results[1]["inserted"] == 1


def test_import_csv_sample():
    from pathlib import Path

    sample_path = Path(__file__).resolve().parent.parent / "sample.csv"
    stats = crawler.import_csv(str(sample_path))
    assert stats["inserted"] == 3
    assert stats["updated"] == 0

    stats_again = crawler.import_csv(str(sample_path))
    assert stats_again["inserted"] == 0
    assert stats_again["updated"] == 3

