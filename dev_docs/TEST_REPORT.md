# Contest Hub — 測試報告 (TEST_REPORT.md)

## 2026-12-11 — Stage A～D 恢復驗證
- **執行環境**：Windows (win32), Python 3.14.7 (`.venv\bin\python.exe`), pytest 9.2.0
- **指令**：`python -m pytest -v`
- **結果**：**34 passed in 1.50s**
  - `tests/test_app.py` (4 passed)
  - `tests/test_crawler.py` (10 passed)
  - `tests/test_export.py` (5 passed)
  - `tests/test_rules.py` (10 passed)
  - `tests/test_stages_abcd.py` (5 passed)
- **Mock / Dry Run 測試**：
  - `gcal_sync.py --dry-run`：PASS（無憑證時優雅略過，exit 0）
- **真實外部 API 測試**：
  - Google Calendar API 真實同步：**BLOCKED**（缺少 `GOOGLE_SERVICE_ACCOUNT_JSON` 與 `GCAL_ID_*`）
  - Gemini API 真實呼叫：**BLOCKED**（尚未提供 `GEMINI_API_KEY`）
