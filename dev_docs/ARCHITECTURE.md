# Contest Hub — 系統架構 (ARCHITECTURE.md)

## 雙部署架構
1. **GitHub Pages (`docs/`)**：公開靜態競賽網站、搜尋篩選、靜態行事曆、5 份 `.ics`、`contests.json`、`upcoming.json` (ESP32)、`status.json`。
2. **Flask Backend (`app.py`)**：本機/容器執行，提供動態頁面、手動新增 `/add`、`/api/upcoming`、AI 即時搜尋、`/portfolio` 學習歷程照片上傳與 PDF 生成。

## 模組結構
- `db.py`：SQLite 初始化、Migration、upsert 與查詢
- `rules.py`：學制/類別/升學關聯規則式備援
- `crawler.py`：固定官方來源爬蟲（robots.txt、2 秒間隔、retry）
- `export.py`：JSON / ICS / status 匯出與 `--restore`、`--merge-catalog`、`--merge-manual`
- `gcal_sync.py`：Google Calendar API 分流同步（支援 `--dry-run`）
- `ai/` (Stage E)：Gemini / Mock Provider、Schema、Prompts、快取、Token 統計
- `discovery/` (Stage F)：混合式競賽搜尋、Query Builder、來源驗證與登錄
- `parsers/` (Stage G)：HTML/PDF 簡章解析、日期與多階段時程擷取、混合分析與去重
- `portfolio/` (Stage I)：圖片分析、內容生成、版型引擎、PDF 渲染與壓縮
