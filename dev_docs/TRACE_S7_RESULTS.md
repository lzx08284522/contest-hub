# Trace. Web 驗收紀錄 2026-12-15

基準 312df43。使用專案 .venv312 與 127.0.0.1:8000，測試使用獨立隨機帳號，安全及破壞性操作在隔離資料庫。保留既有十組成果，這次只輸出流程所需檔案。

## 已核對

- CHECK_TRACE 正常。後端檔案與 health 均為 f8e4af1769c80213。瀏覽器入口 HTTP 實取 main.dart.js、shell.js、NotoSansTC.ttf 和建置目錄逐位元相符。招生 API 實取 8 組。
- Dart analyze 無問題、Flutter widget 通過，Web 建置成功。Python 原有 99 項與新增 4 項在修正新測試多餘 fixture 後完整通過，75.85 秒，Starlette TestClient 的 httpx 棄用警告 1 項。紀錄 .ai_cache/s7-final.log。
- Chromium 與 Edge 各自使用新環境及一般視窗完成登入測試，.ai_cache/login.log。8000 實際操作 FLOW PASS，包含合成語音、學習紀錄、相片、競賽、行事曆、PDF 與 DOCX。升學及專案分析通過。這幾項在字型修正前執行。
- 手機 390 與 Edge 桌機 1280 啟動後關閉分頁再離線重開。初測畫面繁中缺字，已隨附 Google Fonts Noto Sans TC 及 OFL，複測 36 個公開資源、恢復連線、手機畫面文字可讀。截圖 .ai_cache/trace-offline。離線仍無法直接登入或解鎖私人資料。
- axe-core 在 Chromium 390 淺色、1280 深色，各測登入頁及展開所有設定的製作中心，未回報 violations，對比仍有 incomplete。Tab、Space 同意控制及啟用、停止提醒已操作。修正提醒註冊可能取得根目錄 worker 的問題，複測通過。證據 .ai_cache/trace-access。未涵蓋全部 Flutter 路由及輔助技術，也未證明關閉瀏覽器仍會準時背景通知。
- 8000 手機尺寸製作中心實際上傳合成圖片，Windows OCR 精確辨識「學習歷程測試」。手動修訂後，改動補充回答會撤回傳送勾選。缺少雲端模型時顯示錯誤並保留草稿，再匯出 PDF 及 Word。兩者含修訂文字與圖，PDF 兩頁已渲染檢視。.ai_cache/studio/source-check.* 僅為錯誤復原樣本。
- 本機 SQLite 備份在 .trace-private/backups，含敏感資料，禁止分享。記憶體還原、完整性、外鍵、七表筆數通過。隔離帳號隱私、備份復原、密碼及救援流程通過。PGlite 驗證 SQL、RLS 及跨帳號約束，未連真實 Supabase。
- 官方活動 5 個網址 6 筆均讀取，資格與五筆日期引文吻合，臺師大科技營頁面摘要變動維持待審。無覆寫公開截止日。招生涵蓋範圍見 TRACE_COVERAGE.md。

## 未結案

- OpenRouter 公開 models HTTP 200。z-ai/glm-5.3:free 宣告文字及結構化輸出，nvidia/nemotron-3.5-super-vl:free 及 meta/muse-ember-1.1:free 宣告圖片、response_format 和 structured_outputs。只證明目錄能力。模型清單會變動。無金鑰，合成品質測試 BLOCKED。未傳學生資料，未呼叫 Gemini。個人選材目前用規則比對及可選的簡章脈絡，真實 AI 引文、圖片理解、繁中敘事、追問和備援品質未通過驗收。引文、數字及部分詞彙檢查不能證明每句語義正確。
- 開發待辦包括更多招生管道解析、跨站活動發現及長期變更基準、全頁鍵盤與對比稽核、離線私人草稿冷開啟、完整雲端持久層與身分映射。未部署雲端排程，未接觸私人日曆。
- 外部設定集中於 EXTERNAL_SETUP_REQUIRED.md。程式缺口不屬人工驗收。
