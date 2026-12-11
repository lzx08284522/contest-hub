"""Google OAuth 2.0 電腦版應用程式授權流程（支援 Token 保存與自動刷新）。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

# Google CalDAV v2 官方支援的 OAuth 2.0 Scope
CALDAV_SCOPES = ["https://www.googleapis.com/auth/calendar"]


def get_oauth_credentials(
    credentials_file: Path | None = None,
    token_file: Path | None = None,
    interactive: bool = False,
) -> Any:
    """載入或刷新 OAuth 2.0 Credentials；不曾要求使用者輸入 Google 帳號密碼。"""
    cred_path = Path(credentials_file or os.getenv("GOOGLE_OAUTH_CREDENTIALS_FILE", "credentials.json"))
    tok_path = Path(token_file or os.getenv("GOOGLE_OAUTH_TOKEN_FILE", "token.json"))

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    creds = None
    if tok_path.exists():
        creds = Credentials.from_authorized_user_file(str(tok_path), CALDAV_SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        tok_path.write_text(creds.to_json(), encoding="utf-8")
        return creds

    if not interactive:
        return None

    if not cred_path.exists():
        raise FileNotFoundError(f"找不到 Google OAuth 憑證檔：{cred_path}")

    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(str(cred_path), CALDAV_SCOPES)
    creds = flow.run_local_server(port=0)
    tok_path.write_text(creds.to_json(), encoding="utf-8")
    return creds
