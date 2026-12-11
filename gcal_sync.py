"""Google Calendar 自動同步模組（Stage C）。

功能：
1. 讀取 docs/data/contests.json，將有截止日的競賽同步到 3 個對應學制的 Google 日曆：
   - 國中 -> GCAL_ID_JUNIOR
   - 高中 -> GCAL_ID_SENIOR
   - 高職 -> GCAL_ID_VOCATIONAL
2. 使用 Service Account（環境變數 GOOGLE_SERVICE_ACCOUNT_JSON）驗證。
   若環境變數未設定，優雅略過並以 exit code 0 結束，不讓 GitHub Actions 失敗。
3. 事件 ID 以 base32hex（僅含 a-v 與 0-9）固定產生，並標記 extendedProperties.private.managedBy="contest-hub"。
4. 清理已移除、無截止日或已過期超過 30 天的「本程式建立」事件，絕不碰觸手動建立的事件。
5. 支援 --dry-run 模式與 HTTP 429/403 rateLimit 指數退避重試。
"""

import argparse
import base64
import hashlib
import json
import os
import sys
import time
from datetime import date, timedelta
from pathlib import Path

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from rules import DISCLAIMER, parse_levels_value

SCOPES = ["https://www.googleapis.com/auth/calendar"]
CONTESTS_JSON = Path(__file__).resolve().parent / "docs" / "data" / "contests.json"
EXPIRE_GRACE_DAYS = 30

LEVEL_ENV_MAP = [
    ("國中", "GCAL_ID_JUNIOR"),
    ("高中", "GCAL_ID_SENIOR"),
    ("高職", "GCAL_ID_VOCATIONAL"),
]


def make_gcal_event_id(url: str, level: str) -> str:
    """產生符合 Google Calendar v3 規範（僅含 a-v 與 0-9，長度 5~1024）的固定事件 ID。"""
    digest = hashlib.sha256(f"{url}|{level}".encode("utf-8")).digest()
    return base64.b32hexencode(digest).decode("ascii").lower().rstrip("=")


def _execute_with_backoff(request_fn, max_retries: int = 4, base_delay: float = 1.0):
    """執行 Google API 請求，遇到 429 或 403 rateLimit 時進行指數退避重試。"""
    for attempt in range(max_retries):
        try:
            return request_fn()
        except HttpError as exc:
            status = getattr(exc.resp, "status", None)
            content = str(getattr(exc, "content", b""))
            is_rate_limit = status == 429 or (
                status == 403 and ("rateLimit" in content or "userRateLimitExceeded" in content)
            )
            if is_rate_limit and attempt < max_retries - 1:
                time.sleep(base_delay * (2 ** attempt))
                continue
            raise


def build_event_body(item: dict, level: str) -> dict:
    """組合單筆 Google Calendar 全天事件內容。"""
    dl = item["deadline"]
    dl_date = date.fromisoformat(dl)
    next_day = (dl_date + timedelta(days=1)).isoformat()
    url = item["url"]
    adm_note = (
        item.get("admission_junior")
        if level == "國中"
        else item.get("admission_senior")
    ) or item.get("admission") or DISCLAIMER

    desc_lines = [
        f"適用學制：{level}",
        f"主辦單位：{item.get('organizer') or '未標註'}",
        f"競賽類別：{item.get('category') or '一般競賽'}",
        f"升學關聯：{adm_note}",
        f"原始連結：{url}",
    ]
    return {
        "summary": f"【報名截止】{item['title']}",
        "description": "\n".join(desc_lines),
        "start": {"date": dl},
        "end": {"date": next_day},
        "extendedProperties": {
            "private": {
                "managedBy": "contest-hub",
                "contestUrl": url,
                "level": level,
            }
        },
        "reminders": {
            "useDefault": False,
            "overrides": [
                {"method": "popup", "minutes": 7 * 24 * 60},
                {"method": "popup", "minutes": 24 * 60},
            ],
        },
    }


def _is_within_sync_window(deadline_str: str | None, today: date) -> bool:
    """只同步有合法截止日且未過期超過 30 天的競賽。"""
    if not deadline_str:
        return False
    try:
        dl = date.fromisoformat(deadline_str)
    except ValueError:
        return False
    return dl >= (today - timedelta(days=EXPIRE_GRACE_DAYS))


def sync_calendar(
    service,
    calendar_id: str,
    items: list[dict],
    level: str,
    today: date | None = None,
    dry_run: bool = False,
) -> dict:
    """同步單一學制日曆，回傳 inserted/updated/deleted 統計。"""
    today = today or date.today()
    desired: dict[str, dict] = {}
    for item in items:
        if not item.get("url") or not item.get("title"):
            continue
        levels = parse_levels_value(item.get("levels") or item.get("level"))
        if level not in levels:
            continue
        if not _is_within_sync_window(item.get("deadline"), today):
            continue
        eid = make_gcal_event_id(item["url"], level)
        desired[eid] = build_event_body(item, level)

    # 列出現有由 contest-hub 管理的事件（絕不碰觸未標記 managedBy=contest-hub 的事件）
    existing_managed: dict[str, dict] = {}
    page_token = None
    while True:
        resp = _execute_with_backoff(
            lambda pt=page_token: service.events()
            .list(
                calendarId=calendar_id,
                privateExtendedProperty="managedBy=contest-hub",
                singleEvents=False,
                pageToken=pt,
            )
            .execute()
        )
        for ev in resp.get("items", []):
            if ev.get("id"):
                existing_managed[ev["id"]] = ev
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    stats = {"inserted": 0, "updated": 0, "deleted": 0}

    for eid, body in desired.items():
        if eid in existing_managed:
            if not dry_run:
                _execute_with_backoff(
                    lambda e=eid, b=body: service.events()
                    .update(calendarId=calendar_id, eventId=e, body=b)
                    .execute()
                )
            stats["updated"] += 1
        else:
            if not dry_run:
                insert_body = dict(body)
                insert_body["id"] = eid
                _execute_with_backoff(
                    lambda b=insert_body: service.events()
                    .insert(calendarId=calendar_id, body=b)
                    .execute()
                )
            stats["inserted"] += 1

    for eid in existing_managed:
        if eid not in desired:
            if not dry_run:
                _execute_with_backoff(
                    lambda e=eid: service.events()
                    .delete(calendarId=calendar_id, eventId=e)
                    .execute()
                )
            stats["deleted"] += 1

    return stats


def load_contests_items(json_path: Path = CONTESTS_JSON) -> list[dict]:
    """讀取 docs/data/contests.json 的 items 清單。"""
    if not json_path.exists():
        return []
    data = json.loads(json_path.read_text(encoding="utf-8"))
    items = data.get("items")
    return items if isinstance(items, list) else []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="同步競賽截止日至 Google Calendar")
    parser.add_argument("--dry-run", action="store_true", help="僅預覽異動數量，不實際寫入日曆")
    parser.add_argument("--json", type=Path, default=CONTESTS_JSON, help="contests.json 路徑")
    args = parser.parse_args(argv)

    sa_raw = (os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON") or "").strip()
    cal_targets = [
        (level, os.environ.get(env_name, "").strip())
        for level, env_name in LEVEL_ENV_MAP
        if os.environ.get(env_name, "").strip()
    ]

    if not sa_raw or not cal_targets:
        print("未設定 GOOGLE_SERVICE_ACCOUNT_JSON 或日曆 ID（GCAL_ID_*），略過 Google Calendar 同步。")
        return 0

    try:
        sa_info = json.loads(sa_raw)
        creds = service_account.Credentials.from_service_account_info(sa_info, scopes=SCOPES)
        service = build("calendar", "v3", credentials=creds, cache_discovery=False)
    except Exception as exc:
        print(f"[警告] Google Calendar 認證初始化失敗：{exc}")
        return 1

    items = load_contests_items(args.json)
    mode_tag = "[DRY-RUN] " if args.dry_run else ""
    for level, cal_id in cal_targets:
        stats = sync_calendar(service, cal_id, items, level=level, dry_run=args.dry_run)
        print(
            f"{mode_tag}[{level}] 同步完成 → 新增 {stats['inserted']}、"
            f"更新 {stats['updated']}、清理 {stats['deleted']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
