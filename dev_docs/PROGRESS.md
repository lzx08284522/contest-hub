# Contest Hub — 開發進度 (PROGRESS.md)

- **目前 Stage**：完成 **Stage H：行事曆及個人化推薦**，進入 **Stage I：AI 學習歷程 PDF 產生器**
- **最新本機 Commit**：`e1e4a15`（待提交 Stage H）

## 已完成任務
- Stage A～D (`dff55bc`)
- 持久化開發紀錄 (`bd4342b`)
- Stage E：`ai/` 模組 (`ee9f318`)
- Stage F：`discovery/` 模組 (`a047bea`)
- Stage G：`parsers/` 模組與 DB Migration (`e1e4a15`)
- Stage H：`recommend.py`、`docs/calendar.html`、`docs/calendar.js`、`docs/settings.html`、`docs/recommend.js`、`tests/test_calendar_recommend.py`（48/48 passed）

## 正在進行的任務
- Stage E：AI 核心引擎 (`ai/` 模組與 `.env.example`)

## 尚未完成的任務
- Stage E、F、G、H、I、J、K

## 修改過的檔案（本次 Session）
- `AGENTS.md`
- `.clinerules/project.md`
- `dev_docs/PROJECT_SPEC.md`
- `dev_docs/ARCHITECTURE.md`
- `dev_docs/TASKS.md`
- `dev_docs/PROGRESS.md`
- `dev_docs/TEST_REPORT.md`
- `dev_docs/SOURCES.md`
- `dev_docs/NEXT_SESSION.md`

## 已知問題與外部依賴
- **BLOCKED (外部憑證)**：Google Calendar 真實 API 同步缺少 `GOOGLE_SERVICE_ACCOUNT_JSON` 與 `GCAL_ID_*`（已透過 Mock 測試與 `--dry-run` 驗證）。
- **BLOCKED (外部憑證)**：Gemini 真實 API 呼叫需 `GEMINI_API_KEY`（Stage E 起將實作完整 Mock Provider 供離線驗證）。

## 最近測試結果
- `pytest -v`：34 passed in 1.50s (2026-12-11)
