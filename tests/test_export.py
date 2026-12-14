"""export.py 單元測試：JSON 結構、upcoming.json、.ics 內容、manual.csv 合併優先權與 JSON 回填。"""

import json
from datetime import date, timedelta

import crawler
import db
import export


def _seed_mixed_data(today: date):
    rows = [
        # 已過期（不應出現在 upcoming.json 與 contests.ics）
        crawler.make_row(
            title="已截止比賽",
            url="https://example.com/past",
            deadline=(today - timedelta(days=2)).isoformat(),
            organizer="主辦A",
            summary="高職技能競賽",
            source="測試",
            deadline_source="auto",
        ),
        # 無 deadline（不應出現在 upcoming.json 與 contests.ics）
        crawler.make_row(
            title="無截止日公告",
            url="https://example.com/none",
            deadline=None,
            organizer="主辦B",
            summary="科展訊息",
            source="測試",
            published_at=today.isoformat(),
        ),
    ]
    # 6 筆尚未截止的競賽（upcoming.json 應只取前 5 筆並依日期排序）
    for offset in [30, 5, 15, 2, 10, 20]:
        rows.append(
            crawler.make_row(
                title=f"未來競賽+{offset}天",
                url=f"https://example.com/future-{offset}",
                deadline=(today + timedelta(days=offset)).isoformat(),
                organizer="教育部",
                summary="高中職專題實作競賽",
                source="測試爬蟲",
                deadline_source="auto",
            )
        )
    for r in rows:
        db.upsert(r)


def test_export_json_and_upcoming_structure(tmp_path):
    today = date(2026, 12, 8)
    _seed_mixed_data(today)

    out_dir = tmp_path / "docs" / "data"
    res = export.export_all(
        output_dir=out_dir,
        manual_csv=tmp_path / "no_manual.csv",
        catalog_csv=None,
        today=today,
    )
    assert res["skipped"] is False
    from discovery.verify_exports import verify
    assert verify(out_dir, today) == (8, 6, 5)
    assert res["total"] == 8
    assert res["upcoming"] == 5

    contests_raw = (out_dir / "contests.json").read_text(encoding="utf-8")
    assert "\\u" not in contests_raw  # ensure_ascii=False，中文不可被跳脫
    contests_data = json.loads(contests_raw)
    assert contests_data["version"] == 1
    assert "generated_at" in contests_data
    assert len(contests_data["items"]) == 8

    expected_keys = {
        "id",
        "title",
        "organizer",
        "url",
        "deadline",
        "published_at",
        "level",
        "levels",
        "level_reason",
        "category",
        "admission",
        "admission_junior",
        "admission_senior",
        "summary",
        "source",
        "deadline_source",
        "electronics_related",
        "typical_month",
        "eligibility",
        "region_note",
        "status",
    }
    assert set(contests_data["items"][0].keys()) == expected_keys
    statuses = {it["title"]: it["status"] for it in contests_data["items"]}
    assert statuses["已截止比賽"] == "已截止"
    assert statuses["無截止日公告"] == "待公告"
    assert statuses["未來競賽+2天"] == "報名中"

    upcoming_data = json.loads((out_dir / "upcoming.json").read_text(encoding="utf-8"))
    assert upcoming_data["version"] == 1
    assert len(upcoming_data["items"]) == 5
    # 應依 deadline 由近到遠排序：+2, +5, +10, +15, +20
    assert [it["title"] for it in upcoming_data["items"]] == [
        "未來競賽+2天",
        "未來競賽+5天",
        "未來競賽+10天",
        "未來競賽+15天",
        "未來競賽+20天",
    ]
    for it in upcoming_data["items"]:
        assert set(it.keys()) == {"title", "deadline", "level", "levels"}


def test_export_ics_uid_alarms_and_filtering(tmp_path):
    today = date(2026, 12, 8)
    _seed_mixed_data(today)

    out_dir = tmp_path / "docs" / "data"
    export.export_all(
        output_dir=out_dir,
        manual_csv=tmp_path / "no_manual.csv",
        catalog_csv=None,
        today=today,
    )
    ics_text = (out_dir / "contests.ics").read_bytes().decode("utf-8")
    assert "\r\n" in ics_text

    # 取消 RFC 5545 折行以便檢查完整內容
    unfolded = ics_text.replace("\r\n ", "")

    assert "BEGIN:VCALENDAR" in unfolded
    assert "已截止比賽" not in unfolded
    assert "無截止日公告" not in unfolded
    assert unfolded.count("BEGIN:VEVENT") == 6
    assert "DTSTART;VALUE=DATE:20261210" in unfolded
    assert "DTEND;VALUE=DATE:20261211" in unfolded
    assert "TRIGGER:-P7D" in unfolded
    assert "TRIGGER:-P1D" in unfolded
    assert "僅供參考，請以當年度簡章為準" in unfolded
    assert "https://example.com/future-2" in unfolded

    uid = export.make_ics_uid("https://example.com/future-2")
    assert uid.startswith("contest-") and uid.endswith("@contest-hub")
    assert f"UID:{uid}" in unfolded
    # 同網址多次產生 UID 必須一致
    assert uid == export.make_ics_uid("https://example.com/future-2")


def test_manual_csv_merge_priority_and_no_crawler_overwrite(tmp_path):
    # 1. 先由爬蟲寫入一筆 auto 資料（沒有或有舊截止日）
    db.upsert(
        crawler.make_row(
            title="全國小論文比賽（爬蟲版）",
            url="https://www.shs.edu.tw/essay",
            deadline="2027-03-01",
            organizer="爬蟲單位",
            summary="舊摘要",
            source="某來源",
            deadline_source="auto",
        )
    )

    # 2. manual.csv 同一 url 指定截止日 2027-03-15，應覆蓋並標記 manual
    manual_csv = tmp_path / "manual.csv"
    manual_csv.write_text(
        "title,organizer,url,deadline,summary,level,category\n"
        "全國小論文比賽（人工校對）,圖書館輔導團,https://www.shs.edu.tw/essay,2027-03-15,人工補充摘要,高中高職皆可,一般競賽\n",
        encoding="utf-8",
    )
    stats = export.merge_manual_csv(manual_csv)
    assert stats == {"inserted": 0, "updated": 1}

    with db.conn() as c:
        row = dict(c.execute("SELECT * FROM contests WHERE url=?", ("https://www.shs.edu.tw/essay",)).fetchone())
    assert row["deadline"] == "2027-03-15"
    assert row["deadline_source"] == "manual"
    assert row["level"] == "高中高職皆可"

    # 3. 爬蟲之後再次執行並嘗試寫入不同的 auto deadline，不可覆蓋 manual 的截止日
    db.upsert(
        crawler.make_row(
            title="全國小論文比賽（爬蟲再次抓取）",
            url="https://www.shs.edu.tw/essay",
            deadline="2027-02-20",
            organizer="爬蟲單位",
            summary="新摘要",
            source="某來源",
            deadline_source="auto",
        )
    )
    with db.conn() as c:
        after = dict(c.execute("SELECT * FROM contests WHERE url=?", ("https://www.shs.edu.tw/essay",)).fetchone())
    assert after["deadline"] == "2027-03-15"
    assert after["deadline_source"] == "manual"


def test_restore_from_json_and_empty_overwrite_guard(tmp_path):
    today = date(2026, 12, 8)
    _seed_mixed_data(today)

    out_dir = tmp_path / "docs" / "data"
    export.export_all(
        output_dir=out_dir,
        manual_csv=tmp_path / "no_manual.csv",
        catalog_csv=None,
        today=today,
    )

    # 模擬新的乾淨資料庫（就像 GitHub Actions 新 runner）
    fresh_db = tmp_path / "fresh.db"
    db.DB_PATH = fresh_db
    db.init()

    # 若資料庫是空的且舊 JSON 有資料，不得用空資料覆蓋
    guard_res = export.export_all(
        output_dir=out_dir,
        manual_csv=tmp_path / "no_manual.csv",
        catalog_csv=None,
        today=today,
    )
    assert guard_res["skipped"] is True
    assert json.loads((out_dir / "contests.json").read_text(encoding="utf-8"))["items"]

    # 從 JSON 回填後應完整還原 8 筆資料
    restored = export.restore_from_json(out_dir / "contests.json")
    assert restored == 8


def test_real_catalog_csv_merge_preserves_deadlines(tmp_path):
    from pathlib import Path

    catalog_path = Path(__file__).resolve().parent.parent / "data" / "catalog.csv"
    stats = export.merge_catalog_csv(catalog_path)
    assert stats["inserted"] >= 30

    # 針對目錄中的某網址先設入人工截止日，再次合併目錄時不可被空白日期覆蓋
    target_url = "https://www.shs.edu.tw/Customer/Information/EssayIndex"
    db.upsert(
        crawler.make_row(
            title="115學年度小論文寫作比賽",
            url=target_url,
            deadline="2027-03-15",
            organizer="圖書館輔導團",
            summary="人工校對",
            source="manual.csv",
            deadline_source="manual",
        )
    )
    export.merge_catalog_csv(catalog_path)
    with db.conn() as c:
        row = dict(c.execute("SELECT * FROM contests WHERE url=?", (target_url,)).fetchone())
    assert row["deadline"] == "2027-03-15"
    assert row["deadline_source"] == "manual"

