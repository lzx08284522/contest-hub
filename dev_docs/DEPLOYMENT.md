# Contest Hub — 雙部署架構說明 (DEPLOYMENT.md)

## 1. GitHub Pages（公開靜態前端）
- 目錄：`docs/`（由 `main` 分支自動發布）
- 內容：首頁競賽搜尋 (`index.html`)、內建行事曆 (`calendar.html`)、個人設定與推薦 (`settings.html`)、PWA (`manifest.json`, `sw.js`)、5 份 `.ics`、`contests.json`、`upcoming.json` (ESP32)、`status.json`。
- 自動更新：`.github/workflows/update.yml` 每日台灣時間 07:00 執行，含 `concurrency`、`timeout-minutes: 15`、`pytest` 驗證與空資料防護。

## 2. Flask Backend / Docker（AI 與學習歷程後端）
- 適用功能：AI 即時搜尋、`/portfolio` 照片上傳與 PDF 生成、`/add` 手動新增、`/api/admin/refresh`。
- 本機執行：
  ```powershell
  .\.venv\bin\python.exe app.py
  ```
- Docker 建置與啟動：
  ```powershell
  docker build -t contest-hub .
  docker run -p 5000:5000 --env-file .env contest-hub
  ```
- 安全提醒：切勿將 `.env`、Service Account JSON、使用者照片或生成的私人 PDF 放入 `docs/` 或提交至 Git。
