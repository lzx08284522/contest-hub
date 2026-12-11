"""Stage H: 行事曆事件色標與個人化推薦測試。"""

from __future__ import annotations

from datetime import date

from recommend import build_calendar_events, recommend_contests


def test_build_calendar_events_colors_and_only_confirmed_dates():
    contests = [
        {
            "id": 1,
            "title": "全國技藝競賽",
            "registration_start": "2027-02-01",
            "deadline": "2027-03-01",
            "submission_deadline": "2027-03-15",
            "final_date": "2027-05-10",
            "level": "高職",
            "url": "https://example.edu.tw/1",
        },
        {
            "id": 2,
            "title": "未公布日期競賽",
            "deadline": None,
            "level": "高中",
            "url": "https://example.edu.tw/2",
        },
    ]
    events = build_calendar_events(contests)
    assert len(events) == 4
    color_by_type = {e["type"]: e["color"] for e in events}
    assert color_by_type["registration_start"] == "#0d6efd"
    assert color_by_type["deadline"] == "#dc3545"
    assert color_by_type["submission_deadline"] == "#ffc107"
    assert color_by_type["final_date"] == "#6f42c1"


def test_recommend_contests_returns_reasons():
    contests = [
        {
            "id": 1,
            "title": "全國電子科專題與 AI 創新競賽",
            "level": "高職",
            "levels": ["高職"],
            "category": "專題/創意",
            "electronics_related": "是",
            "deadline": "2027-04-01",
            "summary": "適合電子科、資訊工程方向學生參與。",
        },
        {
            "id": 2,
            "title": "全國學生音樂比賽",
            "level": "國中",
            "levels": ["國中"],
            "category": "一般競賽",
            "electronics_related": "否",
            "deadline": "2026-01-01",
            "summary": "音樂演奏比賽。",
        },
    ]
    profile = {
        "level": "高職",
        "department": "電子科",
        "target_major": "資訊工程",
        "interests": ["AI"],
    }
    recs = recommend_contests(contests, profile, today=date(2027, 1, 1))
    assert len(recs) == 1
    assert recs[0]["id"] == 1
    assert any("高職" in r for r in recs[0]["recommend_reasons"])
    assert any("電子科" in r for r in recs[0]["recommend_reasons"])
