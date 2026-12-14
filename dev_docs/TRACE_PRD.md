# Trace. — Product Upgrade Master Plan V1.0

## 0. 最高優先指令

正式將 Contest Hub 升級為：

Trace.｜高中生 AI 學習歷程整合平台

這不是單純更改網站名稱，而是完整的產品定位、功能、資料庫、前後端及手機 APP 架構升級。

現有專案位於：

D:\專題\contest-hub

沿用現有 Git Repository，不重新建立一個完全無關的專案。

先確認中斷前的 Git 狀態、未提交修改、測試結果及交接文件。

保留現有 Contest Hub 所有有效功能與競賽資料。

暫停原本 Stage P+ 正式部署工作，重新規劃 Trace. 的完整產品架構。

ESP32 繼續暫停。

## 1. 產品定位

目標使用者為台灣高中職學生。

產品不限定競賽型學生，必須支援：

- 普通高中課程成果。
- 技職專業實作。
- 自主學習。
- 社團活動。
- 志工服務。
- 證照。
- 競賽。
- 營隊及研習。
- 專題研究。
- 升學準備。

產品核心流程：

DISCOVER → CAPTURE → ANALYZE → PRESENT

探索機會、記錄學習、AI 分析、成果呈現。

## 2. 技術架構

目標技術選型：

- Flutter：iOS / Android APP。
- FastAPI：後端 REST API。
- Supabase PostgreSQL：資料庫。
- Supabase Auth：身份驗證。
- Supabase Storage：照片、錄音及文件。
- Python：爬蟲及 AI 服務。
- BeautifulSoup：網頁解析。
- Playwright：動態網頁及端到端測試。
- LLM API：AI 結構化分析。
- STT Provider：語音轉文字。
- ReportLab 或既有成熟 PDF 引擎：PDF 匯出。
- python-docx：Word 匯出。
- GitHub Actions：自動更新及測試。

現有 Flask、SQLite、PDF、爬蟲、Tavily、Gemini、Google Calendar 程式碼必須先評估可重用性。

禁止為了更換技術框架而重寫已驗證的核心邏輯。

採用漸進式遷移，保留原本可運行網站，直到新架構通過驗收。

## 3. 專案目錄規劃

在確認既有架構後，逐步整理為：

- apps/mobile：Flutter APP。
- apps/web：既有網站或後續 Web 介面。
- services/api：FastAPI。
- services/crawler：競賽及活動搜尋。
- services/ai：AI 與 STT。
- services/export：PDF / DOCX。
- services/calendar：日曆服務。
- database/migrations：資料庫遷移。
- tests：測試。
- dev_docs：技術文件。

不得直接大量移動檔案導致現有功能失效。

## 4. APP UI 與 UX

底部五個主要分頁：

### 首頁

- 今日任務。
- 近期活動。
- 學習紀錄統計。
- 進行中的專案。
- 最近學習紀錄。
- 近期截止競賽。
- 快速紀錄。

### 日曆

- 月曆。
- 週曆。
- 自訂事件。
- 學習紀錄事件。
- 活動及報名期限。
- 已完成、進行中、待參加。
- Google Calendar 整合。

### 歷程

- 個人專案。
- 學習紀錄。
- AI 學習時間軸。
- 能力標籤。
- 問題及解決方法。
- 照片及證據。
- 專案關聯。

### 探索

- 競賽。
- 營隊。
- 研習。
- 自主學習機會。
- 官方來源。
- 報名期限。
- 搜尋及篩選。
- 收藏。
- 個人化推薦。

### 個人中心

- 使用者資料。
- 學校及年級。
- 興趣領域。
- 升學目標。
- AI 科系分析。
- 能力分析。
- 匯出中心。
- 隱私設定。
- 資料備份及刪除。

建立全域快速新增按鈕，支援：

- 語音。
- 拍照。
- 文字。
- 文件。

設計風格採用簡潔、現代化、手機優先的 Trace. 品牌介面。

支援繁體中文、深色模式及響應式設計。

## 5. 模組 A：升學機會探索

沿用 Contest Hub 已有的競賽搜尋及官方來源驗證能力。

擴充：

- 競賽、營隊及研習。
- 興趣及科系分類。
- 報名資格。
- 報名開始及截止日期。
- 活動日期。
- 活動費用。
- 官方簡章。
- 收藏及參與狀態。
- 個人化推薦。
- 加入個人日曆。
- 報名提醒。

推薦必須具備可解釋的理由，不得虛構大學招生採計條件。

保留原始公告、驗證時間及資料來源。

## 6. 模組 B：個人學習日曆

建立獨立個人日曆資料模型。

支援：

- 月曆、週曆。
- 自訂學習事件。
- 活動事件。
- 報名截止提醒。
- 專案里程碑。
- 已完成、進行中、待參加。
- 與學習紀錄關聯。
- ICS 匯出。
- Google Calendar 授權同步。

現有五個公開競賽專用行事曆繼續保留。

不得將不同使用者的私人行事曆混在一起。

## 7. 模組 C：學習紀錄中心

建立完整 CRUD 功能。

每筆紀錄支援：

- 標題。
- 實際發生時間。
- 原始文字。
- 原始語音。
- 照片。
- 文件。
- 所屬專案。
- 關聯活動。
- 學習內容。
- 遇到的問題。
- 解決方法。
- 學習成果。
- 心得及反思。
- 能力標籤。
- 修改歷史。

支援自動儲存草稿。

語音轉文字及 AI 整理失敗時，仍然能儲存原始紀錄。

AI 整理結果必須經過使用者確認才正式採用。

## 8. 模組 D：AI 學習時間軸

支援：

- 依實際發生時間排序。
- 依專案篩選。
- 依日期區間篩選。
- 依能力標籤篩選。
- 專案里程碑。
- 階段成果。
- 問題及解決方案。
- 照片及證據呈現。
- 專案關聯分析。
- 能力成長趨勢。

AI 分析結果必須能回溯至原始紀錄及證據。

## 9. 模組 E：AI 升學分析

使用者可建立多個升學目標：

- 目標大學。
- 目標科系。
- 招生管道。
- 招生年度。
- 官方招生條件。

分析：

- 現有經歷。
- 相關能力。
- 可用證據。
- 尚缺少的證據。
- 可補充的學習方向。
- 推薦活動。
- 可整理成升學資料的專案。

不得將 AI 推薦當成官方錄取標準。

不得在缺少可靠依據時預測錄取機率。

每項分析須標明官方條件或系統推論。

## 10. 模組 F：成果匯出中心

支援：

- PDF。
- DOCX。
- 日期區間。
- 選擇專案。
- 選擇學習紀錄。
- 選擇照片及附件。
- 自訂封面。
- 自訂排版。
- 時間軸報告。
- 專題成果報告。
- 個人能力整理。
- 原始資料備份。

保留既有 PDF 模板及繁體中文輸出能力。

匯出內容不得自動增加使用者未確認的經歷。

## 11. 資料庫設計

至少建立：

- users / profiles
- projects
- records
- evidence
- opportunities
- calendar_events
- tags
- record_tags
- goals
- enrollments
- exports
- sources
- ai_jobs
- record_revisions

依實際需求增加：

- opportunity_deadlines
- notifications
- user_preferences
- project_relations
- record_opportunities

活動、日曆事件、學習紀錄、專案必須為不同資料模型。

原始輸入與 AI 整理內容必須分開保存。

建立：

- UUID。
- Foreign Key。
- Index。
- Migration。
- 資料驗證。
- 使用者資料隔離。
- Row Level Security。
- 私人 Storage。
- 限時存取連結。

既有 SQLite 競賽資料必須有安全的遷移工具。

遷移前備份，遷移後核對資料數量及內容。

## 12. AI 核心設計

建立統一 AI Provider Interface。

支援：

- 競賽資訊結構化。
- 語音轉文字。
- 照片內容分析。
- 學習紀錄整理。
- 能力標籤。
- 專案關聯。
- 科系適配分析。
- 資料不足時的追問。

AI 輸出使用 JSON Schema 驗證。

保留：

- 原始輸入。
- AI 輸出。
- 模型資訊。
- 使用者確認狀態。
- 修改歷史。
- 錯誤紀錄。

Gemini 目前回傳 HTTP 402。

不得重複呼叫已知不可用的 API。

建立免費額度限制及 AI 不可用時的降級機制。

評估可用的免費替代 Provider，但不得自行購買服務或規避額度限制。

AI 不可用時，使用者仍須能正常記錄、管理及匯出資料。

## 13. API 規劃

建立版本化 API，例如 /api/v1。

至少包含：

- 使用者身份驗證及個人資料。
- Records CRUD。
- Projects CRUD。
- Evidence 上傳及下載。
- Calendar CRUD。
- Opportunities 搜尋。
- Enrollments。
- Goals。
- AI Organize。
- Transcribe。
- Tags。
- Exports。
- Notifications。

身份驗證優先採用 Supabase Auth。

FastAPI 必須驗證使用者身份及資源所有權。

不得信任前端自行傳入的 user_id。

建立 OpenAPI 文件及統一錯誤回應。

## 14. 安全及隱私

目標使用者包含未成年學生。

必須具備：

- 使用者資料隔離。
- 私人照片及錄音。
- 檔案上傳限制。
- 檔案類型驗證。
- API Rate Limit。
- 身份驗證。
- 管理員權限。
- 個資刪除。
- 帳號刪除。
- 資料備份。
- 隱私設定。
- AI 資料處理告知。

API Key 只能放在安全的後端環境。

不得將 Supabase service role key 放入 Flutter APP。

不得預設公開學生學習資料。

## 15. 開發 Roadmap

### Trace Stage T0：現有系統稽核

- 檢查 Git 狀態。
- 保存中斷前進度。
- 建立功能差異清單。
- 建立現有程式碼重用清單。
- 建立 Trace PRD。
- 建立架構文件。
- 建立資料庫 ERD。
- 建立 API 規格。
- 建立開發追蹤清單。

### Trace Stage T1：基礎架構

- Flutter 環境檢查。
- 建立 APP。
- 建立 FastAPI。
- 建立資料庫 Migration。
- Supabase Auth。
- 使用者資料隔離。
- APP 五大分頁。

### Trace Stage T2：學習紀錄 MVP

- 註冊登入。
- 個人專案。
- 學習紀錄 CRUD。
- 照片及文件。
- 學習日曆。
- 時間軸。
- PDF 匯出。

### Trace Stage T3：AI 紀錄助手

- 語音轉文字。
- AI 結構化整理。
- 照片分析。
- 能力標籤。
- 資料不足追問。
- 使用者確認流程。

### Trace Stage T4：活動探索整合

- 遷移 Contest Hub 競賽資料。
- 保留官方來源爬蟲。
- 營隊及研習。
- 搜尋及推薦。
- 收藏。
- 報名狀態。
- 日曆及提醒。

### Trace Stage T5：升學分析

- 升學目標。
- 官方招生條件。
- 經歷分析。
- 證據分析。
- 專案關聯圖。
- 能力成長分析。

### Trace Stage T6：成果匯出

- PDF。
- DOCX。
- 自訂模板。
- 日期及專案篩選。
- 完整資料備份。

### Trace Stage T7：完整驗收與部署

- Flutter APP 測試。
- Android 實際運行。
- Web 測試。
- API 測試。
- 資料庫測試。
- 多使用者安全測試。
- AI 真實測試。
- 爬蟲真實測試。
- 免費部署方案。
- GitHub Actions。
- 自動更新。
- 完整端到端驗收。

iOS 若受 Windows 開發環境限制，建立可供後續 macOS / Xcode 驗證的專案，不得宣稱已通過 iOS 實機測試。

## 16. 驗收情境

建立兩個獨立測試帳號。

使用者 A 必須能：

1. 註冊及登入。
2. 建立個人專案。
3. 拍照或上傳照片。
4. 錄製語音。
5. 轉換文字。
6. 使用 AI 整理紀錄。
7. 確認並修改 AI 結果。
8. 查看學習時間軸。
9. 搜尋競賽。
10. 收藏競賽。
11. 加入個人日曆。
12. 建立升學目標。
13. 查看能力及證據分析。
14. 匯出繁體中文 PDF。
15. 匯出 DOCX。
16. 備份或刪除個人資料。

使用者 B 不得存取使用者 A 的任何私人資料。

所有功能必須具有真實資料流，不得以假資料或只有 UI 畫面冒充完成。

## 17. 開發限制

- 全程使用 Codex。
- 優先使用免費資源。
- 保留既有 Contest Hub。
- 不自行 Git Push。
- 不自行正式部署。
- 不購買付費 API。
- 不洩漏憑證。
- 不修改私人行事曆。
- 不刪除有效資料。
- 不虛構測試結果。
- 暫停 ESP32。
- 不再處理 Ollama 或 Cline。
- 每個階段建立 Git Checkpoint。
- 持續更新 NEXT_SESSION.md。
- 節省 Codex Token。
- 外部帳號建立、授權及安裝需要人工操作時，提供明確步驟。

## 18. 立即開始

先執行 Trace Stage T0。

將本指令完整保存至 dev_docs/TRACE_PRD.md。

建立 TRACE_ROADMAP.md、TRACE_ARCHITECTURE.md、TRACE_PROGRESS.md。

確認既有功能與新產品需求之間的差異。

完成可重用程式碼盤點後，直接進入 T1。

不要只更改網站名稱，不要只建立 UI，不要停留在規劃階段。

持續自主開發、測試、排錯及建立 Checkpoint。

最終目標是完整的 Trace. 手機 APP 及可運行的後端服務。