# Trace. 開發路線

以 TRACE_PRD.md 原文為準。每階段交付可重現驗收記錄，再以本機提交保存。P+ 部署、ESP32、舊版成果報告暫停。

|階段|交付與驗收門檻|
|---|---|
|T0|保存交接、盤點重用邊界、PRD、ERD、API 與風險清單|
|T1|獨立 API、Auth、RLS 遷移、雙帳號隔離、行動五頁與健康檢查|
|T2|專案與紀錄增刪改查、證據、日曆、時間軸、草稿與繁中 PDF|
|T3|原始語音保留、轉錄、結構驗證、建議可拒絕及修改，確認才寫入新版|
|T4|唯讀備份、核對舊資料、來源驗證、活動分類、收藏、報名提醒|
|T5|學校及科系目標、官方條件來源、證據差距、能力趨勢，禁止錄取率預測|
|T6|依紀錄及專案輸出 PDF、DOCX、附件與可攜備份，確認不夾帶他人資料|
|T7|Android、Web、真實服務與跨帳號驗收。iOS 留待 macOS 與 Xcode。未授權禁止發布|

## 現況與缺口

|可重用程式|既有能力|Trace. 所需變更|
|---|---|---|
|app.py、templates、docs|Flask 與 Pages、推薦、收藏、瀏覽器工作階段|保留原站，Flutter 只對新版 API 登入，不能把現有 LocalStorage 當作多人資料庫|
|db.py、export.py、data|以網址合併競賽與人工優先、ICS、JSON|以 UUID 匯入唯讀快照，逐筆核對，學習紀錄另建私有模型|
|crawler.py、discovery、parsers|官方爬取、PDF、Tavily、來源覆核|新增活動類型、費用及驗證時間，搜尋候選不自動公開|
|ai、portfolio|Gemini、額度、照片重編碼、Chromium 排版|402 禁止再試，增加 STT 接口、結構驗證、確認及溯源|
|calendar_sync|五個專用日曆、穩定 UID|個人日曆獨立資料與授權，不共用舊版 OAuth|
|tests、.github/workflows|Playwright、快照與測試|增加 API 所有權、手機與資料遷移測試，CI 不持有學生檔案|
