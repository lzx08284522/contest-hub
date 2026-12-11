"""Stage M: Google OAuth 2.0 本機瀏覽器授權與 5 個專用行事曆管理工具。"""

from __future__ import annotations

import argparse
from pathlib import Path

from googleapiclient.discovery import build

from calendar_sync.google_oauth import get_oauth_credentials
from calendar_sync.sync import CALENDAR_ENV_MAP


def _update_env_var(env_path: Path, key: str, value: str) -> None:
    if not env_path.exists():
        return
    lines = env_path.read_text(encoding="utf-8").splitlines()
    updated = False
    out = []
    for line in lines:
        if line.strip().startswith(f"{key}="):
            out.append(f"{key}={value}")
            updated = True
        else:
            out.append(line)
    if not updated:
        out.append(f"{key}={value}")
    env_path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Google OAuth 2.0 授權與專用行事曆設定")
    parser.add_argument("--create-calendars", action="store_true", help="自動建立缺少的 5 個 Contest Hub 專用行事曆並寫入 .env")
    args = parser.parse_args()

    print("1. 啟動 Google OAuth 2.0 授權（若尚未授權將開啟瀏覽器）...")
    creds = get_oauth_credentials(interactive=True)
    if not creds:
        raise SystemExit("授權失敗，未取得有效憑證。")
    print("   OAuth 授權成功，已安全保存至 token.json。")

    service = build("calendar", "v3", credentials=creds)
    resp = service.calendarList().list().execute()
    existing = {item.get("summary", ""): item.get("id", "") for item in resp.get("items", [])}

    print("\n2. 目前帳號可用行事曆：")
    for summary, cid in existing.items():
        print(f"   - {summary} ({cid})")

    if args.create_calendars:
        env_path = Path(".env")
        print("\n3. 檢查並建立 5 個 Contest Hub 專用行事曆（不更動私人行事曆）：")
        for _stream, (env_key, cal_name) in CALENDAR_ENV_MAP.items():
            if cal_name in existing:
                cal_id = existing[cal_name]
                print(f"   [已存在] {cal_name}")
            else:
                created = service.calendars().insert(body={"summary": cal_name, "timeZone": "Asia/Taipei"}).execute()
                cal_id = created["id"]
                print(f"   [已建立] {cal_name}")
            _update_env_var(env_path, env_key, cal_id)
        print("   已將 5 個 Calendar ID 寫入 .env。")


if __name__ == "__main__":
    main()
