# Contest Hub — 最終驗收報告 (FINAL_ACCEPTANCE.md)

## 驗收狀態總覽（2026-12-11）

| 功能項目 | 狀態 | 說明 |
| --- | --- | --- |
| 原有爬蟲、SQLite、Flask、ESP32 API、5 份 ICS | **LIVE PASS** | `pytest` 既有 34 項全過，資料格式完全相容 |
| AI 核心引擎 (`ai/`) + Budget Manager (`ai/budget.py`) | **MOCK PASS** | Mock 與 Mocked HTTP 測試通過；真實 Gemini 呼叫待 `.env` 填入 `GEMINI_API_KEY` (**BLOCKED**) |
| Tavily 主動搜尋 (`discovery/tavily_provider.py`) | **MOCK PASS** | Basic 模式、24h 快取與每日/每月額度控管測試通過；真實呼叫待 `.env` 填入 `TAVILY_API_KEY` (**BLOCKED**) |
| HTML/PDF 簡章解析、混合分析、DB Migration (`parsers/`) | **MOCK PASS** | 民國/西元日期、表格、掃描 PDF 備援、A/B/C/D 分級與去重全過 |
| 網站內建行事曆（月/週/列表、5 色）與個人化推薦 | **LIVE PASS** | 靜態頁與 `recommend.py` 測試全過 |
| Google CalDAV + OAuth 2.0 (`calendar_sync/`) | **MOCK PASS** | 穩定 UID、RFC 5545、Dry Run 與 Mocked PUT 全過；真實同步待本機 `credentials.json` 與瀏覽器授權 (**BLOCKED**) |
| AI 學習歷程 PDF 產生器 (`portfolio/` + `/portfolio`) | **MOCK PASS** | 上傳、預覽、下載、暫存清理全過；完整 Chromium 排版待安裝 `playwright`/`Pillow`/`PyMuPDF` (**BLOCKED**) |
| PWA (`manifest.json`/`sw.js`)、深淺色模式、`/api/admin/refresh` | **LIVE PASS** | 私人資產排除快取、Token 驗證與 429 限流測試全過 |
| GitHub Actions 強化 + `Dockerfile` + 一鍵啟動腳本 | **LIVE PASS** | `concurrency`、空資料防護、Windows/Linux 腳本與 `health_check.py` 就緒 |

## 尚未完成／需使用者介入項目
1. 建立專案根目錄 `.env` 並填入 `GEMINI_API_KEY`、`TAVILY_API_KEY`、`GCAL_ID_*`（參考 `dev_docs/API_SETUP.md`）。
2. 將 OAuth 憑證放於專案根目錄 `credentials.json` 並完成首次本機瀏覽器授權（參考 `dev_docs/CALDAV_SETUP.md`）。
3. 確認本機所有 Commit 無誤後，執行 `git push`。
