## 2026-12-19 AI 1 分段佇列、配額、取消與中斷復原

四項隔離故障測試通過。真實 8000 文字 429，備援逾時且測試程序誤觸復原，已將復原移至服務啟動。圖片 404。今日免費製作額度已滿，下一步比對既有輸出及處理來源。

## 2026-12-19 真實文字、離線與無障礙複測

先讀 TRACE_AI_ACCEPTANCE_1219.md、TRACE_PRODUCT_STATUS.md。107 項回歸通過，8000 實機服務可用。確認首輪 GLM 六段及雙格式兩頁，圖片限流、補寫空回應仍受阻。下步優先改善模型耗時及補答可靠性，保留免費與隱私限制，勿重設金鑰或把失敗測試當通過。未授權雲端或推送。

## 2026-12-19 Trace 核實資管三組及補強雲端草稿隔離

招生 API 共 11 組。PGlite 通過兩版遷移及跨帳號隔離。未部署，待查無障礙及補寫結果。

## 2026-12-19 Trace 免費模型實測、引文防護與升學選材

GLM 5.3 實測六筆來源，初稿與雙格式在 .ai_cache/live-ai/aa0122d7。圖片 429，請保留隱私設定。107 項 Python 通過。下一步驗證局部補寫。

## 2026-12-19 Trace 離線密語草稿、同步及招生候選分類

8000 離線密語測試通過。候選中 7 頁已發布、271 需審查、9 頁需複核。下步核對真實模型結果與測試產物。

## 2026-12-15 S8 — 集中外部服務一次性設定及受阻狀態

下一步 先看 TRACE_S7_RESULTS 與 TRACE_COVERAGE，模型品質需私密設定，雲端未授權。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 S7 — 補繁中離線字型，驗證同意、提醒、匯出與無障礙

下一步 續接 S8 外部設定，剩餘工程見 TRACE_S7_RESULTS。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 S6 — 公開資源離線冷啟動與 SQLite 備份還原演練

下一步 測試與外部設定文件。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 S4-S5 — 校正招生頁碼、擴至八組並比對個人證據

下一步 離線冷啟動與回歸。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 S3 — 活動資格、日期證據及來源變動審查

下一步 招生簡章核實。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 S1-S2 — 免費模型分流、補充回答與目標選材

下一步 官方資料流程。未設定金鑰，生成品質受阻。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 P5-P7 — 本機 OCR、AI 證據驗證、製作中心十份樣本及 Web 完整回歸紀錄

下一步 以 TRACE_PRODUCT_STATUS.md 的缺口接續，真實文字與圖片生成、Google OAuth、雲端及實機未驗證。保留 Gemini 402，不推送部署。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 P4 — 一次性復原碼、密碼變更、其他裝置登出、個人隱私、附件與本機備份復原、選用背景提醒

下一步 最終 Web 驗收與交付。Google 與 AI 外部設定未授權。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 P2-P3 — 新增可查證科技營與自主學習、四組招生條件、依據化專案及目標推薦

下一步 完成帳號安全與資料復原，補上驗收報告。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 P1 — 製作中心與五版型、編排、選材、離線加密工作稿與實際列印預覽

下一步 擴充官方活動與升學對照，安全復原及背景提醒。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 P0 — 加入免費與本機模型介面、來源驗證及每日呼叫上限

下一步 製作中心與實際瀏覽器驗收。無模型設定，真實推論未驗證。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 Web-7 — 完成本機驗收與 PRD 對照、科系及專案實測、標籤與提醒隔離

下一步 維持 8000 Web First。先讀 TRACE_ACCEPTANCE.md、TRACE_SECURITY.md 和 MANUAL_VERIFICATION_REQUIRED.md。未完成項目保留，Gemini 402 不重試。勿發佈私人資料。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 Web-6 — 報告預覽與編輯入口、佐證缺漏、專案關聯、能力月統計、官方條件對照、週曆與個人 ICS

下一步 擴充自動驗收及交付，Google 專用日曆需本人授權。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-15 Web-5 — 恢復中斷前管理驗收、登入與報告證據

下一步 修正活動分類測試定位，接續 PRD 差距。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 Web-4 — 修復帳密送出、重整與重開登入還原、限流共用及報告分頁版型

下一步 補齊隔離管理測試與最終驗收紀錄。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 Web-3 — 時間軸報告選擇日期專案與紀錄、目標年度及簡章連結、專案附件統計、隔離瀏覽器驗收

下一步 Web First。服務 127.0.0.1:8000 保持開啟。待補官方招生條件核驗、能力趨勢與完整關聯圖、生成式整理及影像分析、個人 Google 授權、手機實機安裝及相機。Gemini 402 BLOCKED。PGlite 僅本機，真實 Supabase 尚未驗收。原生及部署暫停。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 Web-2 — 桌面導覽雙欄、平板側欄、手機五分頁、專案標籤統計與帳號刪除

下一步 持續完成 T5、T6 和 Web 驗收。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 Web-1 — 固定 8000 同源啟動與健康檢查，獨立開發資料

下一步 優先 Flutter Web，暫停原生建置與部署。Gemini 402 BLOCKED。Supabase 雲端未驗收。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 T4 — 私有遷移核對145筆，公開141筆競賽及兩項活動，興趣推薦、收藏提醒與報名進度

下一步 T5 證據整理，Flutter 合併驗收待執行。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 T3 — 離線中文轉錄與修改確認流程

下一步 T4 活動探索。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 T2 — 私人附件、草稿、時間軸、PDF DOCX 與備份，完整回歸 86 passed

下一步 T3 處理離線整理與人工確認，Gemini 402 不再呼叫，T4 需唯讀遷移。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 T1 — Trace. Flutter 五頁、FastAPI 與本機隔離、Supabase 遷移，84 passed

下一步 T2 私人證據與匯出，雲端驗收待設定，見 TRACE_RUN.md。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 T0 — Trace. PRD 原文、架構、ERD、API、重用盤點及路線圖，舊站 82 passed

下一步 T1 平行新增 FastAPI、Flutter、遷移，不改舊站。Gemini 402 禁用。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 P+4 — 學生手機操作含真實官網、ICS、照片、原文 PDF、跨瀏覽器隔離，7 passed，未成功生成 AI

下一步 依新指令暫停 P+ 正式部署並啟動 Trace T0，Gemini 402 停用。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 P+3 — 真實專用五曆 17 新增、28 讀回，排程不帶 OAuth，4 tests passed；Gemini 仍 402

下一步 P+4 學生操作與 P+5 隔離。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 P+2 — 新增 3 筆有日期原文的競賽，公開 141 筆、8 筆未截止，6 tests passed

下一步 P+3 專用日曆與更新失敗恢復。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 P+1 — Tavily 三次真實查詢、OAuth 五個專用日曆核對成功，Gemini 清單 200 生成 402，停重試並原文降級，6 項單測通過

下一步 P+2 官方人工資料及 P+3 專用同步已獲本輪授權，禁止私人日曆。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 P4 — Waitress 5050 本機十路由通過，76 項完整回歸及資料切換後 3 項相關測試通過

下一步 見 DEPLOYMENT.md。公開 138 筆、本機 142 筆，127 筆公開截止日未知。後續優先官方來源查核、Docker 與雲端驗證，Q R 暫停。自動審核拒絕停止舊 5000 程序，請用 5050。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 Web3 — 輪替僅收錄有截止日資料，排除意見徵詢與活動日期，10 passed

下一步 P4 部署復原。使用 .venv312，未授權外部寫入、部署及推送。

## 2026-12-14 P3 — 限制公開寫入、PDF 禁用網路和腳本、離線原文及下載內容驗收，3 passed

下一步 P4 容器與每日更新復原。使用 .venv312，未授權外部寫入、部署及推送。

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

# Contest Hub — 開發任務清單 (TASKS.md)

## Stage A～D：基礎擴充、ICS、Google Calendar 與監控
- [x] 恢復與檢查 Stage A～D 未提交修改
- [x] 執行 `pytest -v` 全部通過（34 passed）
- [x] 建立 Stage A～D 本機 Git Commit 檢查點 (`dff55bc`)

## 持久化開發紀錄
- [x] 建立 `AGENTS.md`、`.clinerules/project.md` 與 `dev_docs/*`

## Stage E：AI 核心引擎 (`ai/`)
- [x] 建立 `.env.example` 與 `ai/config.py`
- [x] 建立 `ai/schemas.py` 與 `ai/prompts.py`
- [x] 建立 `ai/provider.py`、`ai/mock_provider.py`、`ai/gemini_provider.py`（含 timeout、retry、rate limit、cache、token 紀錄）
- [x] 新增 `tests/test_ai.py` 並通過測試
- [x] 本機 Git Commit (Stage E)

## Stage F：AI 主動搜尋全台競賽 (`discovery/`)
- [x] 建立 `discovery/query_builder.py`（民國/西元年、學制、類別、科系）
- [x] 建立 `discovery/search_provider.py`（支援合法 Search API / Mock / 混合搜尋）
- [x] 建立 `discovery/source_registry.py` 與 `discovery/source_validator.py`（robots.txt、2s 間隔、錯誤紀錄）
- [x] 建立 `discovery/discover.py`（完整搜尋管線與單點失敗容錯）
- [x] 新增 `tests/test_discovery.py` 並通過測試
- [x] 本機 Git Commit (Stage F)

## Stage G：AI 競賽資料分析 (`parsers/` + DB Migration)
- [x] 建立 `db.py` Migration 擴充欄位（多階段日期、資格、費用、升學等級 A/B/C/D、驗證狀態等，保留既有資料）
- [x] 建立 `parsers/html_parser.py`、`parsers/pdf_parser.py`、`parsers/contest_analyzer.py`（AI + Rule-Based 混合分析、智慧去重）
- [x] 新增 `tests/test_parsers.py` 並通過測試
- [x] 本機 Git Commit (Stage G)

## Stage H：行事曆及個人化推薦
- [x] 新增網站內建行事曆頁面（月/週/列表檢視、5 色事件標記、篩選、詳細資料）
- [x] 新增個人化設定（LocalStorage：學制、年級、科別、目標科系、興趣、地區）與推薦引擎（含推薦理由）
- [x] 確保 5 份 ICS、`gcal_sync.py`、`upcoming.json`、ESP32 API 相容
- [x] 新增 `tests/test_calendar_recommend.py` 並通過測試
- [x] 本機 Git Commit (Stage H)

## Stage I：AI 學習歷程 PDF 產生器 (`portfolio/` + `/portfolio`)
- [x] 建立 `portfolio/image_analyzer.py`、`content_generator.py`、`layout_engine.py`、`image_optimizer.py`、`pdf_renderer.py`、`pdf_optimizer.py`
- [x] 建立 3 種 Jinja2 HTML/CSS 版型（科技工程風、極簡風、正式學術風）
- [x] 新增 Flask `/portfolio` 路由、上傳/預覽/下載與暫存檔自動清理機制（含外部 AI 傳輸告知）
- [x] 新增 `tests/test_portfolio.py` 並通過測試
- [x] 本機 Git Commit (Stage I)

## Stage J：UI 與系統整合
- [x] 統一導覽列（Dashboard、競賽搜尋、競賽行事曆、AI 學習歷程、個人設定）
- [x] 首頁真實統計 Dashboard 與手動更新（含權限/頻率限制）
- [x] 深色/淺色模式切換、手機/電腦響應式優化
- [x] 加入 PWA `manifest.json` 與 `sw.js`（排除快取敏感照片/心得/私人 PDF）
- [x] 新增 `tests/test_ui_integration.py` 並通過測試
- [x] 本機 Git Commit (Stage J)

## Stage K：自動化與部署
- [x] 擴充 `.github/workflows/update.yml`（concurrency、timeout、異常資料量檢查、測試驗證後同步）
- [x] 建立 `Dockerfile` 與部署說明
- [x] 執行全套 `pytest -v` 驗收並更新 `dev_docs/TEST_REPORT.md`
- [x] 本機 Git Commit (Stage K)
