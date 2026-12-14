"""Stage J: UI 整合、PWA 與受保護手動更新端點測試。"""

from __future__ import annotations

import json
from pathlib import Path

import app as app_module


def test_pwa_manifest_and_sw_exclude_private_assets():
    manifest = json.loads(Path("docs/manifest.json").read_text(encoding="utf-8"))
    assert manifest["short_name"] == "Contest Hub"
    sw_text = Path("docs/sw.js").read_text(encoding="utf-8")
    assert "/portfolio" in sw_text
    assert ".pdf" in sw_text


def test_admin_refresh_auth_and_rate_limit(client, monkeypatch):
    monkeypatch.setenv("ADMIN_UPDATE_TOKEN", "secret-token-123")
    app_module._LAST_MANUAL_REFRESH_TS = 0.0

    r_unauth = client.post("/api/admin/refresh")
    assert r_unauth.status_code == 403

    r_ok = client.post("/api/admin/refresh", headers={"X-Admin-Token": "secret-token-123"})
    assert r_ok.status_code == 202

    r_limit = client.post("/api/admin/refresh", headers={"X-Admin-Token": "secret-token-123"})
    assert r_limit.status_code == 429

def test_search_admin(client, monkeypatch, tmp_path):
    monkeypatch.setenv("ADMIN_UPDATE_TOKEN", "test-only-123")
    monkeypatch.setenv("AI_CACHE_DIR", str(tmp_path))
    assert client.get("/admin/search").status_code == 200
    assert client.get("/api/admin/search").status_code == 403
    r = client.get("/api/admin/search", headers={"X-Admin-Token":"test-only-123"})
    assert r.status_code == 200
    assert b"test-only-123" not in r.data
    assert r.headers["Cache-Control"] == "no-store"
    assert "limits" in r.json["budget"]
