## 2026-12-20 分段額度耗盡時停止目錄查詢並保存實站驗收

126 passed，1 個 TestClient 棄用警告，見 .ai_cache/dec20-final.log。8000 重啟後 Chromium OCR 及兩種匯出通過，Edge 核對額度標示。真實模型 6/8，補答逾時、圖片限流、初稿 JSON 無效。先查端點健康再恢復補答，續做招生待審、活動來源、畫布無障礙及雲端隔離。詳見 TRACE_AI_ACCEPTANCE_1220.md。

## 2026-12-20 核對本機備份還原的模型額度及全表內容

唯讀快照及記憶體還原完成，完整性、外鍵及逐列核對通過，包含 model_attempts。未上傳私人資料。活動重查 5 個來源 6 筆均可讀，2 筆待審。下步保留完整回歸與真實模型結果。

## 2026-12-20 修正製作中心對比與停止通知時的離線保護

8000 Chromium 明暗兩種配置共 14 個畫面 axe 無回報違規，製作中心色彩斷言、鍵盤及停止通知通過。保留排程失敗警告，見 .ai_cache/axe-final.log。Flutter 畫布仍需另核對。下一步確認分段間額度。

## 2026-12-20 招生跨頁證據核對與分管道待審佇列

四來源 3643 筆，3633 筆待審含 8 組部分核實。9 件版面異常已重建來源仍待審查。3 項解析測試通過。下一步確認實際生成及網站回歸。

## 2026-12-20 鎖定單一 AI 服務程序並驗證跨程序隔離

19 項本機測試通過，含子程序異常退出、重啟、取消、防止重複執行與重送、404、429、逾時與 JSON 中斷。記錄 .ai_cache/worker120。下一步 8000 先補答、視覺、初稿，真實使用量以 attempts 為準。

## 2026-12-20 保存中斷前 AI 證據核對、品質樣本與招生批次解析

中斷前 115 項通過，8000 OCR 與照片雙格式通過。下一步限制任務復原的服務權限及跨程序鎖定。台北 12/20 03:37 本機使用 0/8，供應商額度另計。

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

# Contest Hub — 測試報告 (TEST_REPORT.md)

## 2026-12-11 — Stage M+ 最終整合驗收（Python 3.12 `.venv312`）
- **`pytest -v`**：56 passed（含 Playwright Chromium + PyMuPDF 正式壓縮驗證）
- **M+2 CalDAV Dry Run**：**LIVE DRY RUN PASS**（`all`: 11、`senior`: 10、`vocational`: 11、`electronics`: 4，共 36 筆，等待使用者確認後寫入）
- **M+3 Chromium 三版型 PDF**：**LIVE PASS**（`tech`: 0.251 MB、`minimal`: 0.251 MB、`academic`: 0.309 MB，皆使用 `playwright_chromium`）
- **M+5 Flask 單一入口**：整合 `/calendar`、`/settings`、`/portfolio`、`/data/*`、PWA 資產至 `http://127.0.0.1:5000`

## 2026-12-11 — Stage M 真實 API 驗證
- **`pytest -v`**：56 passed
- **`health_check.py --live`**：
  - Tavily basic search：**LIVE PASS**（命中 24h 快取，本日消耗 2 點 / 上限 10 點）
  - Gemini (`gemini-flash-latest`)：**LIVE PASS**（tokens=66，使用 `x-goog-api-key` Header）
- **M3 真實搜尋 + Gemini 分析**：**LIVE PASS**（`queries=1, raw=1, accepted=1, errors=0, official=True`）
- **M4 真實 Gemini 學習歷程生成**：**LIVE PASS**（PDF 輸出於 `test_outputs/live_portfolio_tech.pdf`，`fallback_basic_pdf`）
- **M2 Google CalDAV 真實同步**：**BLOCKED**（`token.json` 已就緒，但 Google Cloud 專案尚未啟用 Google Calendar API）

## 2026-12-11 — Stage J 驗證
- **指令**：`python -m pytest -v`
- **結果**：**52 passed in 5.80s**（新增 `tests/test_ui_integration.py` 2 項全過：PWA manifest 與 SW 排除私人資產、`/api/admin/refresh` Token 權限與 429 頻率限制）

## 2026-12-11 — Stage I 驗證
- **指令**：`python -m pytest -v`
- **結果**：**50 passed in 5.81s**（新增 `tests/test_portfolio.py` 2 項全過：完整學習歷程 HTML/PDF 管線、Flask `/portfolio` 上傳與 PDF 下載）
- **備註**：本機 `.venv` 未安裝 `playwright`/`PIL`/`PyMuPDF`，PDF 渲染以 `fallback_basic_pdf` 驗證（完整繁中字型 Chromium 排版於安裝 Playwright 後自動啟用）

## 2026-12-11 — Stage H 驗證
- **指令**：`python -m pytest -v`
- **結果**：**48 passed in 4.40s**（新增 `tests/test_calendar_recommend.py` 2 項全過：5 色事件標記與僅已確認日期輸出、個人化推薦理由計算）

## 2026-12-11 — Stage G 驗證
- **指令**：`python -m pytest -v`
- **結果**：**46 passed in 3.54s**（新增 `tests/test_parsers.py` 6 項全過：民國/西元日期、HTML 表格與 PDF 附件擷取、混合分析與 A/B/C/D 防護、智慧去重保留 manual 優先權、掃描型 PDF AI 備援、DB Migration）

## 2026-12-11 — Stage F 驗證
- **指令**：`python -m pytest -v`
- **結果**：**40 passed in 1.47s**（新增 `tests/test_discovery.py` 3 項全過：民國/西元關鍵字產生、官方/第三方網域分類、探索管線去重與錯誤容錯）
- **真實外部 API**：Google CSE Search API 真實呼叫為 **BLOCKED**（無 `GOOGLE_CSE_API_KEY` / `GOOGLE_CSE_CX`）

## 2026-12-11 — Stage E 驗證
- **指令**：`python -m pytest -v`
- **結果**：**37 passed in 1.37s**（新增 `tests/test_ai.py` 3 項全過：無 Key 自動降級 Mock、Mock 文字/JSON/圖片/PDF 與快取、Gemini Provider Mock HTTP 與 Token 統計）
- **真實外部 API**：Gemini 真實呼叫仍為 **BLOCKED**（無 `GEMINI_API_KEY`）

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

## O11 2026-12-14
.venv312 pytest -v，67 passed in 15.26s。外部 API 與日曆採模擬，未驗證實際寫入。

## Stage P 本機驗收 2026-12-14

- .venv312 pytest -v 完整回歸 76 passed in 25.89s。最後調整 Flask 本機資料來源後，新增私密性檢查與兩組受影響操作測試共 3 passed。未將重疊測試累加。
- 本機 Waitress 5050 的十個路由均回應 200。JSON 142 筆且 private, no-store，ICS 與 upcoming 各五筆。5000 為先前啟動的舊程序，請使用 5050。
- 公開快照 138 筆，未知截止 127 筆，尚未截止 5 筆。正修官網直接 HTTP 讀取報名期限成功。三個人工資料項目因 robots 無法確認而略過。音樂比賽來源一頁 8 則公告、1 筆截止日，經 Mock 探索流程處理八筆，未寫入正式資料。
- 模擬 Google Calendar 與 AI。無真實外部寫入。Docker CLI 不可用，僅完成設定與本機 WSGI 驗收。未跑雲端 Actions。PyMuPDF 的 fitz 相容匯入有棄用警告。

## Trace T0 2026-12-14
舊站基線 .venv312 pytest -v，82 passed in 24.17s。無外部生成或行事曆寫入。

## Trace T1
pytest -v 84 passed，TestClient 對 httpx 有棄用提示。Flutter widget 1 passed，dart analyze 無問題，Web release 編譯成功。node tests/trace_rls.mjs 驗證跨帳號與 FK。

## Trace T2
pytest -v 86 passed in 31.69s，httpx 棄用提示 1。Dart 靜態分析、元件測試及 Web 編譯通過。Playwright 在 390px 完成測試註冊並查看舊站公開競賽。
T3 2026-12-14 pytest -v 88 passed，Flutter analyze、widget、Web release 成功。Vosk 合成音實測有同音字錯誤。
T4 pytest -v 89 passed，原始 SQLite 唯讀快照逐筆相同。
Web-1 START 與 CHECK 回傳健康，143 筆活動。
Web-2 Flutter analyze、widget、release 通過。隔離啟停測試通過。Playwright 圖片及 WAV 上傳、Vosk 確認、PDF、DOCX 實測，PDF 目視與 Word 結構檢查。
Web-3 pytest -v 89 passed、1 httpx 棄用警告。Flutter analyze、widget 1、Web release 成功。tests/trace_web_flow.py FLOW PASS。1366 桌面操作、820 及 390 日曆截圖，Chromium 虛擬麥克風與 Vosk、附件上傳、中文 PDF、DOCX、時間軸 DOCX、搜尋收藏加入日曆。合成音程式誤轉城市，請人工核對。CDP manifest 及 installability 無錯誤，未實機安裝。Word 只檢查結構與內容，未檢視 Word 排版。
Web-4 8000 重現 401 後密碼清空 422，修正後 Chromium／Edge 全新與一般視窗通過。五份 PDF 及 Word 在本機產生，8 頁 PDF 已渲染查核。
Web-5 保存 .ai_cache/recovery-20261215，四組登入通過，五份 PDF 共八頁。管理流程卡在營隊選擇器。
Web-6 實際 8000 報告內容預覽、單筆 PDF 與 Word、時間軸 Word、週曆切換及 ICS 通過。隔離管理與校系、附件及 ICS 隔離測試通過，Google 未連線。
Web-7 93 passed，1 項棄用警告。最終 8000 FLOW PASS，專案對照、手動修訂與篩選匯出通過。五份 Word 原生九頁均已檢視。瀏覽器 JS 與後端建置雜湊核對一致，PWA CDP 無錯誤，未實機安裝。
P0 pytest -v 95 passed。來源核對、拒絕缺憑證與未同意呼叫通過，未送外部服務。
P1 pytest 96 通過。Chromium、Edge 8000 各五份合成案例，PDF 與 Word 皆已產生及渲染。
P2-P3 pytest 97 passed；規則式個人分析依實際選取年度與管道，未預測機率。
P4 pytest 98 passed。Chromium 與 Edge 登入四組過關。隔離 390px 安全流程通過，修正不支援週期同步時通知無法關閉。
P5-P7 99 passed，1 warning。Chromium／Edge、離線工作稿、390px 安全流程、8000 OCR 與 Vosk、真實文件下載，十套 PDF 及 Word 各三十頁。無生成式模型授權，品質測試受阻。
S1-S2 8 passed，JS syntax OK，模型品質 BLOCKED
S3 實際抓取 5 個來源涵蓋 6 筆，1 筆待審，未發布
S4-S5 實際簡章 937 頁，解析 287 候選頁，7 頁逐項核對
S6 離線 Chromium 390 及 Edge 1280 通過，SQLite 備份、PGlite RLS、本機安全流程通過
S7 103 passed，8000 Chromium Edge、OCR、PDF Word、通知及鍵盤操作紀錄見 TRACE_S7_RESULTS
S8 服務設定檔 Git 忽略，未啟用計費
