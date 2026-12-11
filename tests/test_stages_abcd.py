"""Stages A/B/C/D 單元測試：國中分類、5 份 .ics 分流與共用 UID、gcal_sync 模擬測試、爬蟲重試與 status.json。"""

import json
import re
from datetime import date, timedelta
from types import SimpleNamespace

import crawler
import db
import export
import gcal_sync
import rules


def test_stage_a_junior_classification_and_admission_notes():
    levels, reason = rules.classify_levels_with_reason("115學年度國中技藝教育學生技藝競賽")
    assert levels == ["國中"]
    assert rules.derive_level_from_levels(levels) == "國中"
    assert "國中" in reason

    ok, _ = rules.is_relevant_announcement("115學年度全國國中技藝競賽實施計畫")
    assert ok is True

    # 純國小（無國中/高中/高職）應排除
    ok_elem, _ = rules.is_relevant_announcement("115學年度全國國小創意競賽")
    assert ok_elem is False

    adm = rules.admission_notes_by_level("國中技藝競賽", ["國中"])
    assert "免試入學" in adm["junior"]
    assert rules.DISCLAIMER in adm["junior"]


def test_stage_b_five_ics_files_and_shared_uids(tmp_path):
    today = date(2026, 12, 8)
    dl = (today + timedelta(days=10)).isoformat()
    rows = [
        crawler.make_row(
            title="跨學制電子競賽",
            url="https://example.com/cross-elec",
            deadline=dl,
            organizer="教育部",
            summary="國中與高職電子實作",
            source="測試",
            levels=["國中", "高職"],
            electronics_related="是",
        ),
        crawler.make_row(
            title="純高中數理競賽",
            url="https://example.com/senior-only",
            deadline=dl,
            organizer="科教館",
            summary="高中組數理比賽",
            source="測試",
            levels=["高中"],
            electronics_related="否",
        ),
    ]
    for r in rows:
        db.upsert(r)

    out_dir = tmp_path / "docs" / "data"
    export.export_all(output_dir=out_dir, manual_csv=tmp_path / "none.csv", catalog_csv=None, today=today)

    expected_files = [
        "contests.ics",
        "contests-junior.ics",
        "contests-senior.ics",
        "contests-vocational.ics",
        "contests-electronics.ics",
    ]
    for fn in expected_files:
        assert (out_dir / fn).exists(), f"缺少 {fn}"

    all_ics = (out_dir / "contests.ics").read_text(encoding="utf-8").replace("\r\n ", "")
    jr_ics = (out_dir / "contests-junior.ics").read_text(encoding="utf-8").replace("\r\n ", "")
    sr_ics = (out_dir / "contests-senior.ics").read_text(encoding="utf-8").replace("\r\n ", "")
    voc_ics = (out_dir / "contests-vocational.ics").read_text(encoding="utf-8").replace("\r\n ", "")
    elec_ics = (out_dir / "contests-electronics.ics").read_text(encoding="utf-8").replace("\r\n ", "")

    shared_uid = export.make_ics_uid("https://example.com/cross-elec")
    assert f"UID:{shared_uid}" in all_ics
    assert f"UID:{shared_uid}" in jr_ics
    assert f"UID:{shared_uid}" in voc_ics
    assert f"UID:{shared_uid}" in elec_ics
    assert "純高中數理競賽" in sr_ics
    assert "純高中數理競賽" not in jr_ics


def test_stage_c_gcal_event_id_and_mocked_sync(monkeypatch, tmp_path):
    eid = gcal_sync.make_gcal_event_id("https://example.com/test", "高職")
    assert re.fullmatch(r"[a-v0-9]{5,1024}", eid)

    # 測試未設定環境變數時優雅略過（exit 0）
    monkeypatch.delenv("GOOGLE_SERVICE_ACCOUNT_JSON", raising=False)
    monkeypatch.delenv("GCAL_ID_JUNIOR", raising=False)
    monkeypatch.delenv("GCAL_ID_SENIOR", raising=False)
    monkeypatch.delenv("GCAL_ID_VOCATIONAL", raising=False)
    assert gcal_sync.main(["--dry-run"]) == 0

    # 模擬 Google Calendar API 進行新增、更新與只刪 managedBy=contest-hub 測試
    today = date(2026, 12, 8)
    items = [
        {
            "title": "新競賽",
            "url": "https://example.com/new",
            "deadline": (today + timedelta(days=5)).isoformat(),
            "levels": ["高職"],
            "organizer": "教育部",
            "category": "技藝/技能",
        },
        {
            "title": "已存在競賽",
            "url": "https://example.com/existing",
            "deadline": (today + timedelta(days=12)).isoformat(),
            "levels": ["高職"],
            "organizer": "勞動部",
            "category": "技藝/技能",
        },
        {
            "title": "過期超過30天",
            "url": "https://example.com/old",
            "deadline": (today - timedelta(days=40)).isoformat(),
            "levels": ["高職"],
        },
    ]

    existing_id = gcal_sync.make_gcal_event_id("https://example.com/existing", "高職")
    stale_managed_id = gcal_sync.make_gcal_event_id("https://example.com/removed", "高職")

    calls = {"insert": [], "update": [], "delete": []}

    class FakeEvents:
        def list(self, **kwargs):
            assert kwargs.get("privateExtendedProperty") == "managedBy=contest-hub"
            return SimpleNamespace(
                execute=lambda: {
                    "items": [
                        {"id": existing_id, "summary": "舊標題"},
                        {"id": stale_managed_id, "summary": "應被刪除"},
                    ]
                }
            )

        def insert(self, **kwargs):
            calls["insert"].append(kwargs["body"]["id"])
            return SimpleNamespace(execute=lambda: {})

        def update(self, **kwargs):
            calls["update"].append(kwargs["eventId"])
            return SimpleNamespace(execute=lambda: {})

        def delete(self, **kwargs):
            calls["delete"].append(kwargs["eventId"])
            return SimpleNamespace(execute=lambda: {})

    fake_service = SimpleNamespace(events=lambda: FakeEvents())
    stats = gcal_sync.sync_calendar(fake_service, "cal-voc", items, level="高職", today=today, dry_run=False)
    assert stats == {"inserted": 1, "updated": 1, "deleted": 1}
    assert calls["update"] == [existing_id]
    assert calls["delete"] == [stale_managed_id]
    assert len(calls["insert"]) == 1


def test_stage_d_retry_and_status_json(monkeypatch, tmp_path):
    monkeypatch.setattr(crawler.time, "sleep", lambda _s: None)
    attempts = {"n": 0}

    def fake_get(url, headers=None, timeout=15):
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise requests.exceptions.Timeout("temporary")
        return SimpleNamespace(status_code=200, text="ok", raise_for_status=lambda: None)

    import requests

    monkeypatch.setattr(crawler.requests, "get", fake_get)
    resp = crawler._request_with_retry("https://example.com/test", max_retries=3, retry_delays=(0, 0, 0))
    assert resp.status_code == 200
    assert attempts["n"] == 3

    status_path = tmp_path / "status.json"
    crawler.save_status_json(
        [{"name": "來源A", "inserted": 2, "updated": 1, "error": None}],
        status_path=status_path,
    )
    crawler.save_status_json(
        [{"name": "來源A", "inserted": 0, "updated": 0, "error": "timeout"}],
        status_path=status_path,
    )
    saved = json.loads(status_path.read_text(encoding="utf-8"))
    assert saved["sources"][0]["last_result"] == "failed"
    assert saved["sources"][0]["last_success_at"] is not None


def test_stage_c_backoff_and_catalog_junior_count(monkeypatch):
    from pathlib import Path
    import csv
    from googleapiclient.errors import HttpError

    monkeypatch.setattr(gcal_sync.time, "sleep", lambda _s: None)
    tries = {"n": 0}

    def flaky_call():
        tries["n"] += 1
        if tries["n"] < 3:
            resp = SimpleNamespace(status=429, reason="Too Many Requests")
            raise HttpError(resp, b"rateLimitExceeded")
        return {"ok": True}

    res = gcal_sync._execute_with_backoff(flaky_call, max_retries=4, base_delay=0.01)
    assert res == {"ok": True}
    assert tries["n"] == 3

    cat_path = Path(__file__).resolve().parent.parent / "data" / "catalog.csv"
    rows = list(csv.DictReader(cat_path.open("r", encoding="utf-8-sig", newline="")))
    junior_rows = [r for r in rows if "國中" in rules.parse_levels_value(r.get("levels"))]
    assert len(junior_rows) >= 15
