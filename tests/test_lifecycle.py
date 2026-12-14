from datetime import date

from discovery.lifecycle import lifecycle


def test_cross_year():
    row = dict(title="115學年度測試", deadline="2027-01-03")
    assert lifecycle(row)["year"] == 2026
    assert lifecycle({"title": "公告 115年2月3日"})["year"] is None
    assert lifecycle(row, date(2026, 12, 1))["registration_status"].endswith("未知")
    row["registration_start"] = "2026-12-31"
    assert lifecycle(row, date(2026, 12, 1))["registration_status"] == "尚未開始"
    assert lifecycle(row, date(2027, 1, 3))["registration_status"] == "報名中"
    assert lifecycle(row, date(2027, 1, 4))["registration_status"] == "已截止"

def test_merge_conflicts_and_manual_blank():
    from parsers.contest_analyzer import deduplicate_contests
    row = dict(title="測試", organizer="單位", year=2026, deadline="2026-01-01")
    other = dict(row, deadline="2026-02-01")
    assert deduplicate_contests([row, other, row])[0]["deadline"] is None
    manual = dict(row, deadline=None, deadline_source="manual")
    assert deduplicate_contests([row, manual])[0]["deadline"] is None
    assert len(deduplicate_contests([row, dict(row, year=2027)])) == 2
