## 2026-12-14 P2 — 官網 HTTP 日期比對與 Pages 離線行事曆收藏驗收，2 passed

下一步 P3 容器、復原、CI 與啟動驗證。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 P1 — 單程序 API 額度預扣與重試限制、修正隱私告知，8 passed

下一步 官方來源查核、PWA 和部署保護。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 Web2 — 修復雙站收藏、國中篩選、推薦及週曆，3 組 Chromium 操作測試通過

下一步 P 部署隔離、PWA、備份與驗收。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 Web1 — 保留 137 筆原 ID，新增正修專題競賽，移除徵詢意見誤判日期，修正人工學制覆蓋，10 passed

下一步 網站搜尋收藏與行事曆操作驗收。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O11 — 回收中斷前完整回歸結果 67 passed

下一步 網站資料品質與端到端驗收，延後 Q R。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O10 — 修補公開快照 levels，離線核對 JSON、ICS、Google 事件與 ESP32，11 passed

下一步 O11 全回歸，快照仍為 12 月 8 日。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O9 — 新增 /admin/search 與受保護的統計 API，5 passed

下一步 O10 同步一致性。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O8 — 唯讀稽核 137 筆，126 筆缺日期，1 筆疑似非報名截止，1 passed

下一步 O9 搜尋管理中心，python -m discovery.audit 可列出 ID。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O7 — 保留人工空值及同屆跨年公告，避免不同屆次合併，18 passed

下一步 O8 唯讀稽核。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O6 — 探索資料區分學年度與跨年報名，匯出採台灣日期，8 passed

下一步 O7 合併與人工優先。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O5 — 未核驗內容限制為 B C D，區分參考說明及原文，11 passed

下一步 O6 年度與報名狀態。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O4 — 探索結果保留原文證據，衝突日期留空，10 passed

下一步 O5 升學分類，搜尋摘要仍屬未驗證。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O3 — 新增公告與本機 PDF 附件合併解析，7 passed

下一步 O4 來源證據，附件尚未串入 HTTP 下載。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O2 — 加入 python crawler.py --rotate 5，保留未輪到的狀態並退避失敗來源，11 passed

下一步 O3 附件解析，尚未變更每日工作流程。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O1 — 建立可重建的 SQLite 來源目錄，67 個網址含 10 個已設定來源，1 passed

下一步 O2 輪替，python -m discovery.directory 可重建目錄。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 O0 — 修復行事曆溢出與雙環境導覽，離線 Chromium 雙尺寸六頁及 UI 測試 4 passed

下一步 O1 整合官方來源。使用 .venv312，未授權外部寫入、部署及推送。

# Contest Hub — 下次續接指引 (NEXT_SESSION.md)

## 下一步要執行的具體任務
1. **待使用者確認與授權項目（BLOCKED）**：
   - 提供 `GEMINI_API_KEY`（填入 `.env`）以啟用真實 Gemini API 分析與多模態圖片/PDF 理解。
   - 提供 `GOOGLE_CSE_API_KEY` + `GOOGLE_CSE_CX`（選填）以啟用真實 Google Custom Search。
   - 提供 `GOOGLE_SERVICE_ACCOUNT_JSON` + `GCAL_ID_*` 以啟用真實 Google Calendar 同步。
   - （選填）於後端環境安裝 `pillow`、`pymupdf`、`playwright` (`playwright install chromium`) 以啟用完整 Chromium 繁中 PDF 排版。
   - 確認本機所有 Commit 無誤後，由使用者授權執行 `git push`。

## 上一次執行的指令
- `.venv\bin\python.exe -m pytest -v`

## 上一次測試結果
- 52 passed in 5.80s

## 尚未修復的錯誤
- 無

## 需要注意的程式碼位置
- `.gitignore`：確保 `.env`、上傳照片與私人 PDF 不會被提交至 Git。
- `requirements.txt`：後續新增套件時同步更新。
