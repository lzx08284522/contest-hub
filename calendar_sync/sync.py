"""五個專用行事曆（全部／國中／高中／高職／電子科）CalDAV 同步協調器。"""

from __future__ import annotations

import os
from typing import Any

from calendar_sync.caldav_provider import GoogleCalDAVProvider
from calendar_sync.event_builder import STAGE_FIELDS, build_ics_event
from calendar_sync.google_oauth import get_oauth_credentials
from calendar_sync.provider import CalendarSyncProvider

CALENDAR_ENV_MAP = {
    "all": ("GCAL_ID_ALL", "Contest Hub－全部競賽"),
    "junior": ("GCAL_ID_JUNIOR", "Contest Hub－國中競賽"),
    "senior": ("GCAL_ID_SENIOR", "Contest Hub－高中競賽"),
    "vocational": ("GCAL_ID_VOCATIONAL", "Contest Hub－高職競賽"),
    "electronics": ("GCAL_ID_ELECTRONICS", "Contest Hub－電子科競賽"),
}


def _matches_stream(contest: dict[str, Any], stream: str) -> bool:
    if stream == "all":
        return True
    levels = contest.get("levels") or []
    level_str = contest.get("level") or ""
    if stream == "junior":
        return "國中" in levels or "國中" in level_str
    if stream == "senior":
        return "高中" in levels or "高中" in level_str or "皆可" in level_str
    if stream == "vocational":
        return "高職" in levels or "高職" in level_str or "皆可" in level_str
    if stream == "electronics":
        return contest.get("electronics_related") == "是"
    return False


def sync_calendars(
    contests: list[dict[str, Any]],
    provider: CalendarSyncProvider | None = None,
    calendar_ids: dict[str, str] | None = None,
    dry_run: bool = True,
) -> dict[str, Any]:
    """將已確認日期的競賽同步至對應的專用行事曆（不修改非本專案事件）。"""
    cal_map = calendar_ids or {
        stream: os.getenv(env_key, "").strip()
        for stream, (env_key, _) in CALENDAR_ENV_MAP.items()
        if os.getenv(env_key, "").strip()
    }
    if not cal_map:
        return {"status": "skipped", "reason": "尚未設定任何 GCAL_ID_* 行事曆 ID", "actions": []}

    active_provider = provider
    if active_provider is None and not dry_run:
        creds = get_oauth_credentials(interactive=False)
        if not creds or not getattr(creds, "token", None):
            return {"status": "blocked", "reason": "缺少有效的 OAuth 2.0 Token，請先完成本機瀏覽器授權", "actions": []}
        active_provider = GoogleCalDAVProvider(creds.token)
    elif active_provider is None:
        active_provider = GoogleCalDAVProvider("dry-run-token")

    actions: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for stream, cal_id in cal_map.items():
        for contest in contests:
            if not _matches_stream(contest, stream):
                continue
            for field, label in STAGE_FIELDS:
                if not contest.get(field):
                    continue
                try:
                    uid, ics_text = build_ics_event(contest, field, label)
                    res = active_provider.upsert_event(cal_id, uid, ics_text, dry_run=dry_run)
                    res["stream"] = stream
                    actions.append(res)
                except Exception as exc:
                    errors.append({"stream": stream, "title": str(contest.get("title", "")), "error": str(exc)})

    return {
        "status": "dry_run" if dry_run else ("partial_error" if errors else "synced"),
        "synced_count": len(actions),
        "error_count": len(errors),
        "actions": actions,
        "errors": errors,
    }
