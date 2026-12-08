"""pytest 共用測試設定：使用暫存資料庫避免污染正式 contests.db。"""

import sys
from pathlib import Path

import pytest

# 確保測試可從任意工作目錄匯入專案模組
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import app as flask_app  # noqa: E402
import db  # noqa: E402


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """每支測試函式獨立使用臨時 SQLite 資料庫。"""
    test_db_path = tmp_path / "test_contests.db"
    monkeypatch.setattr(db, "DB_PATH", test_db_path)
    db.init()
    return test_db_path


@pytest.fixture()
def client():
    """提供 Flask 測試用戶端。"""
    flask_app.app.config["TESTING"] = True
    with flask_app.app.test_client() as test_client:
        yield test_client
