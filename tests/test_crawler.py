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


def test_extract_deadline_from_text_ranges_and_single():
    assert crawler.extract_deadline_from_text("請於115年8月17日前提出修正意見") is None
    assert crawler.extract_deadline_from_text("比賽日期115年8月1日至115年8月7日") is None
    assert crawler.extract_deadline_from_text("報名於115年8月1日開始") is None
    assert crawler.extract_deadline_from_text("開放報名期間：2026/11/23 ~ 2026/12/11") == "2026-12-11"
    assert crawler.extract_deadline_from_text("報名時間為115年11月24日至12月7日止") == "2026-12-07"
    assert crawler.extract_deadline_from_text("決賽報名系統開放時間：【115 年11 月20 日 】9 時 至 【115年12 月25 日】17 時") == "2026-12-25"
    assert crawler.extract_deadline_from_text("全國統一網路報名至116年1月14日下午5時止") == "2027-01-14"
    assert crawler.extract_deadline_from_text("僅為一般公告，無任何截止時間說明") is None


def test_crawl_pagination_stops_on_repeated_page(monkeypatch):
    monkeypatch.setattr(crawler.time, "sleep", lambda _sec: None)
    requested_urls = []

    def fake_get(url, headers=None, timeout=10):
        requested_urls.append(url)
        if url.endswith("/robots.txt"):
            return SimpleNamespace(status_code=404, text="")
        if "p=2" in url:
            html = '<ul><li><a href="/c/2">全國機器人創意競賽報名公告</a><span class="d">2026-12-02</span></li></ul>'
        else:
            # p=1 與 p=3 回傳相同內容，測試防重複停頁機制
            html = '<ul><li><a href="/c/1">全國技能競賽報名公告</a><span class="d">2026-12-03</span></li></ul>'
        return SimpleNamespace(
            status_code=200,
            text=html,
            encoding="utf-8",
            apparent_encoding="utf-8",
            raise_for_status=lambda: None,
        )

    monkeypatch.setattr(crawler.requests, "get", fake_get)

    res = crawler.crawl(
        {
            "name": "分頁測試來源",
            "url": "https://page.example.com/news?p=1",
            "page_url_template": "https://page.example.com/news?p={page}",
            "max_pages": 4,
            "fetch_detail": False,
            "item": "ul li",
            "title": "a",
            "link": "a",
            "date": "span.d",
            "date_type": "published",
        }
    )
    assert res["pages"] == 3  # 抓第1、2頁，第3頁發現內容與前面重複後停止，不抓第4頁
    assert res["inserted"] == 2
    assert not any("p=4" in u for u in requested_urls)


def test_merge_similar_rows_combines_same_contest():
    r1 = crawler.make_row(
        title="【簡章公告】116年第57屆全國技能競賽分區技能競賽簡章",
        url="https://example.com/skill57-brochure",
        deadline=None,
        organizer="勞動部",
        summary="簡章公告",
        source="測試",
        published_at="2026-10-29",
    )
    r2 = crawler.make_row(
        title="【報名訊息】第57屆全國技能競賽北中南區分區技能競賽115年11月24日開始報名",
        url="https://example.com/skill57-reg",
        deadline="2026-12-07",
        organizer="勞動部",
        summary="報名開放時間至12月7日止",
        source="測試",
        published_at="2026-11-24",
    )
    merged, count = crawler.merge_similar_rows([r1, r2])
    assert count == 1
    assert len(merged) == 1
    assert merged[0]["deadline"] == "2026-12-07"


