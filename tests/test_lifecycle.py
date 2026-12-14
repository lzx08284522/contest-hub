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
