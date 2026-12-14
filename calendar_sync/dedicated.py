"""Synchronize the public snapshot to verified Contest Hub secondary calendars only."""
import argparse
import json
import os
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv
from google.auth.transport.requests import AuthorizedSession

from calendar_sync.caldav_provider import GoogleCalDAVProvider
from calendar_sync.event_builder import TAIPEI_TZ, build_ics_event
from calendar_sync.google_oauth import get_oauth_credentials
from calendar_sync.sync import CALENDAR_ENV_MAP, _matches_stream
from discovery.verify_exports import verify

BASE = "https://www.googleapis.com/calendar/v3"
ROOT = Path(__file__).resolve().parents[1]


def allowed_target(meta, cid, label):
    return (cid.endswith("@group.calendar.google.com") and meta.get("id") == cid
            and meta.get("summary") == label and not meta.get("primary")
            and meta.get("accessRole") == "owner" and not meta.get("deleted"))


def sync(rows, apply=False):
    creds = get_oauth_credentials(interactive=False)
    if not creds:
        raise RuntimeError("OAuth unavailable")
    session = AuthorizedSession(creds)
    dav = GoogleCalDAVProvider(creds.token)
    counts = Counter()
    for stream, (env, label) in CALENDAR_ENV_MAP.items():
        cid = os.getenv(env, "").strip()
        if not cid.endswith("@group.calendar.google.com"):
            counts["blocked"] += 1
            continue
        encoded = quote(cid, safe="")
        try:
            meta = session.get(f"{BASE}/users/me/calendarList/{encoded}", timeout=12)
            meta.raise_for_status()
            if not allowed_target(meta.json(), cid, label):
                counts["blocked"] += 1
                continue
        except Exception:
            counts["metadata_error"] += 1
            continue
        events = f"{BASE}/calendars/{encoded}/events"

        def lookup(uid):
            response = session.get(events, params={"iCalUID": uid, "fields": "items(start,status),nextPageToken"},
                                   timeout=12)
            response.raise_for_status()
            return response.json()["items"]

        for row in rows:
            if not _matches_stream(row, stream):
                continue
            try:
                uid, body = build_ics_event(row, "deadline", "報名截止")
                existing = lookup(uid)
                if not existing:
                    if not apply:
                        counts["planned"] += 1
                        continue
                    # Prevent a race from overwriting an existing calendar object.
                    headers = dav._headers("text/calendar; charset=utf-8")
                    headers["If-None-Match"] = "*"
                    response = dav.session.put(dav._event_url(cid, uid), data=body.encode("utf8"),
                                               headers=headers, allow_redirects=False, timeout=20)
                    if response.status_code not in (200, 201, 204, 412):
                        counts[f"write_http_{response.status_code}"] += 1
                        continue
                    counts["created"] += int(response.status_code != 412)
                    existing = lookup(uid)
                if (len(existing) == 1 and existing[0].get("start", {}).get("date") == row["deadline"]
                        and existing[0].get("status") != "cancelled"):
                    counts["verified"] += 1
                else:
                    counts["review"] += 1
            except Exception as exc:
                counts[type(exc).__name__] += 1
    return dict(counts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    folder = ROOT / "docs/data"
    verify(folder)
    rows = json.loads((folder / "contests.json").read_text("utf8"))["items"]
    today = datetime.now(TAIPEI_TZ).date().isoformat()
    rows = [r for r in rows if (r.get("deadline") or "") >= today]
    stats = sync(rows, args.apply)
    print(json.dumps(stats))
    return int(any(v for k, v in stats.items() if k not in {"verified", "planned", "created"}))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(type(exc).__name__)
        raise SystemExit(1)
