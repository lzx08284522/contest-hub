"""Google CalDAV v2 Provider（使用 OAuth 2.0 Bearer Token 與 HTTPS 憑證驗證）。"""

from __future__ import annotations

from typing import Any

import requests

from calendar_sync.provider import CalendarSyncProvider


class GoogleCalDAVProvider(CalendarSyncProvider):
    """透過 Google CalDAV v2 端點以 OAuth 2.0 Bearer Token 同步事件。"""

    BASE_URL = "https://apidata.googleusercontent.com/caldav/v2"

    def __init__(self, access_token: str, timeout: int = 20) -> None:
        self.access_token = access_token.strip()
        self.timeout = timeout
        self.session = requests.Session()

    def _headers(self, content_type: str | None = None) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {self.access_token}"}
        if content_type:
            headers["Content-Type"] = content_type
        return headers

    def _event_url(self, calendar_id: str, uid: str) -> str:
        return f"{self.BASE_URL}/{calendar_id}/events/{uid}.ics"

    def upsert_event(self, calendar_id: str, uid: str, ics_payload: str, dry_run: bool = False) -> dict[str, Any]:
        url = self._event_url(calendar_id, uid)
        if dry_run:
            return {"action": "dry_run_upsert", "calendar_id": calendar_id, "uid": uid, "url": url}

        resp = self.session.put(
            url,
            data=ics_payload.encode("utf-8"),
            headers=self._headers("text/calendar; charset=utf-8"),
            timeout=self.timeout,
            verify=True,
        )
        resp.raise_for_status()
        return {"action": "upserted", "calendar_id": calendar_id, "uid": uid, "status_code": resp.status_code}

    def delete_event(self, calendar_id: str, uid: str, dry_run: bool = False) -> dict[str, Any]:
        url = self._event_url(calendar_id, uid)
        if dry_run:
            return {"action": "dry_run_delete", "calendar_id": calendar_id, "uid": uid, "url": url}

        resp = self.session.delete(url, headers=self._headers(), timeout=self.timeout, verify=True)
        if resp.status_code == 404:
            return {"action": "not_found", "calendar_id": calendar_id, "uid": uid}
        resp.raise_for_status()
        return {"action": "deleted", "calendar_id": calendar_id, "uid": uid, "status_code": resp.status_code}
