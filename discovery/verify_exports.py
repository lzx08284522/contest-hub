"""Offline consistency gate. Google requests are never sent."""
import json
from datetime import date
from pathlib import Path

from export import build_upcoming_payload, make_ics_uid, _upcoming_rows
from gcal_sync import build_event_body


def verify(folder, today=None):
    payload = json.loads((folder / "contests.json").read_text("utf8"))
    rows = payload["items"]
    if not rows:
        raise ValueError("Empty contest snapshot")
    today = today or date.fromisoformat(payload["generated_at"][:10])
    upcoming = json.loads((folder / "upcoming.json").read_text("utf8"))
    if upcoming != build_upcoming_payload(rows, today=today):
        raise ValueError("ESP32 snapshot mismatch")
    calendar = (folder / "contests.ics").read_text("utf8").replace("\n ", "")
    events = calendar.split("BEGIN:VEVENT")[1:]
    expected = _upcoming_rows(rows, today)
    if len(events) != len(expected):
        raise ValueError("ICS event count mismatch")
    for row, event in zip(expected, events):
        body = build_event_body(row, row.get("level"))
        lines = event.splitlines()
        if "UID:" + make_ics_uid(row["url"]) not in lines:
            raise ValueError("ICS UID mismatch")
        for key in ("start", "end"):
            value = body[key]["date"].replace("-", "")
            if f"DT{key.upper()};VALUE=DATE:{value}" not in lines:
                raise ValueError("Calendar date mismatch")
    return len(rows), len(events), len(upcoming["items"])


if __name__ == "__main__":
    print(verify(Path(__file__).resolve().parents[1] / "docs/data"))
