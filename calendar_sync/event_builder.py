"""RFC 5545 iCalendar 事件建構器（Asia/Taipei 時區、穩定 UID、Contest Hub 專屬標記）。"""

from __future__ import annotations

import hashlib
from datetime import date, datetime, timedelta, timezone
from typing import Any

from icalendar import Calendar, Event

TAIPEI_TZ = timezone(timedelta(hours=8))

STAGE_FIELDS = [
    ("registration_start", "報名開始"),
    ("deadline", "報名截止"),
    ("submission_deadline", "作品繳交"),
    ("preliminary_date", "初賽"),
    ("semifinal_date", "複賽"),
    ("final_date", "決賽"),
    ("competition_date", "正式比賽"),
]


def make_stable_uid(contest: dict[str, Any], stage_field: str) -> str:
    """依競賽官方網址或標題與階段欄位產生穩定 UID，重複同步不產生重複事件。"""
    key = f"{contest.get('url') or contest.get('title', '')}|{stage_field}"
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
    return f"contesthub-{digest}@contest-hub.local"


def build_ics_event(contest: dict[str, Any], stage_field: str, stage_label: str) -> tuple[str, str]:
    """建立單筆全天 VCALENDAR 字串，回傳 (uid, ics_text)。"""
    raw_date = str(contest.get(stage_field) or "")[:10]
    start_dt = date.fromisoformat(raw_date)
    end_dt = start_dt + timedelta(days=1)  # RFC 5545 全天事件 DTEND 為隔日

    uid = make_stable_uid(contest, stage_field)
    cal = Calendar()
    cal.add("prodid", "-//Contest Hub//Taiwan Student Contests//ZH")
    cal.add("version", "2.0")
    cal.add("x-wr-timezone", "Asia/Taipei")

    ev = Event()
    ev.add("uid", uid)
    ev.add("dtstamp", datetime.now(TAIPEI_TZ))
    ev.add("dtstart", start_dt)
    ev.add("dtend", end_dt)
    ev.add("summary", f"[{stage_label}] {contest.get('title', '未命名競賽')}")

    desc_lines = [
        f"主辦單位：{contest.get('organizer') or '請見官方簡章'}",
        f"適用學制：{contest.get('level') or '未分類'}",
        f"參加資格：{contest.get('eligibility') or '請見官方簡章'}",
        f"升學關聯：{contest.get('admission') or '僅供參考，請以當年度簡章為準'}",
        f"官方來源：{contest.get('url') or ''}",
        f"報名網址：{contest.get('registration_url') or contest.get('url') or ''}",
        f"最後更新：{datetime.now(TAIPEI_TZ).isoformat(timespec='seconds')}",
    ]
    ev.add("description", "\n".join(desc_lines))
    if contest.get("url"):
        ev.add("url", contest["url"])
    ev.add("x-contest-hub-managed", "TRUE")

    cal.add_component(ev)
    return uid, cal.to_ical().decode("utf-8")
