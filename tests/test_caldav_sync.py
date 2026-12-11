"""L6: Google CalDAV + OAuth 2.0 單元測試（Mock & Dry Run）。"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from calendar_sync import GoogleCalDAVProvider, build_ics_event, make_stable_uid, sync_calendars


def test_stable_uid_and_ics_event_builder():
    contest = {
        "title": "全國高級中等學校技藝競賽",
        "organizer": "教育部國教署",
        "url": "https://sci-me.k12ea.gov.tw/1",
        "deadline": "2027-09-25",
        "level": "高職",
        "levels": ["高職"],
        "electronics_related": "是",
    }
    uid1 = make_stable_uid(contest, "deadline")
    uid2 = make_stable_uid(contest, "deadline")
    assert uid1 == uid2

    uid, ics = build_ics_event(contest, "deadline", "報名截止")
    assert uid == uid1
    assert "BEGIN:VCALENDAR" in ics
    assert "X-CONTEST-HUB-MANAGED:TRUE" in ics
    assert "Asia/Taipei" in ics


def test_caldav_sync_dry_run_and_mocked_put():
    contests = [
        {
            "title": "全國專題競賽",
            "url": "https://example.edu.tw/1",
            "deadline": "2027-03-15",
            "level": "高職",
            "levels": ["高職"],
            "electronics_related": "是",
        }
    ]
    cals = {"all": "cal-all", "vocational": "cal-voc", "electronics": "cal-elec"}
    dry = sync_calendars(contests, calendar_ids=cals, dry_run=True)
    assert dry["status"] == "dry_run"
    assert dry["synced_count"] == 3

    provider = GoogleCalDAVProvider("fake-bearer-token")
    mock_resp = MagicMock(status_code=201)
    mock_resp.raise_for_status.return_value = None
    with patch("calendar_sync.caldav_provider.requests.put", return_value=mock_resp) as mock_put:
        live = sync_calendars(contests, provider=provider, calendar_ids={"all": "cal-all"}, dry_run=False)
        assert live["status"] == "synced"
        assert live["synced_count"] == 1
        assert mock_put.call_count == 1
        assert mock_put.call_args.kwargs["verify"] is True
