# Trace. 交接與驗收

2026-12-14 T0 完成。最高優先指令完整保存在 TRACE_PRD.md，與原始附件比對 SHA-256 相符。架構、ERD 與契約見 TRACE_ARCHITECTURE.md，差異與重用清單見 TRACE_ROADMAP.md。

- 舊站最近提交 ee7c700。P+4 共 7 項通過，包含真實官方頁面與本機原文 PDF，不含成功 AI 生成。
- 公開 141 筆，其中 8 筆尚未截止。本機 SQLite 另含未公開資料。五個專用日曆已同步，不再觸動。
- Gemini 兩種生成操作皆回傳 402，停止實際呼叫。Tavily 真實查詢已驗證。
- 初始環境未發現 Flutter、Dart、ADB、Supabase CLI、Docker、PostgreSQL 或 Supabase 設定。僅在專案內準備 SDK，不變更系統 PATH。
- 後續須逐項區分本機可用、真實雲端通過、待授權及待實機。

## T1 本機基礎
Flutter 3.50.3 SHA-256 驗證與 Web 建置完成，五頁連接 FastAPI，雙帳號 CRUD、跨帳號拒絕、版本歷史已驗。PostgreSQL 遷移在 PGlite 搭配測試用 Auth 與 Storage schema 通過。雲端 Supabase、Android、iOS 待驗。中文路徑造成 shader compiler 崩潰，build_trace.py 採用暫存 ASCII 路徑。

## T2 本機 MVP
獨立的專案、紀錄、修改歷史、草稿、私人證據、日曆、目標與收藏。Flutter Web 已建置。已驗證真實檔案與繁中 PDF、DOCX、備份及本機帳號刪除，未驗證真機。
T3 部分完成，離線語音、規則整理和人工確認。影像理解與生成式分析未驗收。
T4 私有遷移核對145筆，公開141筆競賽及兩項活動，興趣推薦、收藏提醒與報名進度。T5 證據整理，Flutter 合併驗收待執行
Web-1 固定 8000 同源啟動與健康檢查，獨立開發資料。優先 Flutter Web，暫停原生建置與部署。Gemini 402 BLOCKED。Supabase 雲端未驗收
Web-2 桌面導覽雙欄、平板側欄、手機五分頁、專案標籤統計與帳號刪除。持續完成 T5、T6 和 Web 驗收
Web-3 時間軸報告選擇日期專案與紀錄、目標年度及簡章連結、專案附件統計、隔離瀏覽器驗收。Web First。服務 127.0.0.1:8000 保持開啟。待補官方招生條件核驗、能力趨勢與完整關聯圖、生成式整理及影像分析、個人 Google 授權、手機實機安裝及相機。Gemini 402 BLOCKED。PGlite 僅本機，真實 Supabase 尚未驗收。原生及部署暫停
Web-4 修復帳密送出、重整與重開登入還原、限流共用及報告分頁版型。補齊隔離管理測試與最終驗收紀錄
Web-5 恢復中斷前管理驗收、登入與報告證據。修正活動分類測試定位，接續 PRD 差距
Web-6 報告預覽與編輯入口、佐證缺漏、專案關聯、能力月統計、官方條件對照、週曆與個人 ICS。擴充自動驗收及交付，Google 專用日曆需本人授權
Web-7 完成本機驗收與 PRD 對照、科系及專案實測、標籤與提醒隔離。維持 8000 Web First。先讀 TRACE_ACCEPTANCE.md、TRACE_SECURITY.md 和 MANUAL_VERIFICATION_REQUIRED.md。未完成項目保留，Gemini 402 不重試。勿發佈私人資料
P0 加入免費與本機模型介面、來源驗證及每日呼叫上限。製作中心與實際瀏覽器驗收。無模型設定，真實推論未驗證
P1 製作中心與五版型、編排、選材、離線加密工作稿與實際列印預覽。擴充官方活動與升學對照，安全復原及背景提醒
P2-P3 新增可查證科技營與自主學習、四組招生條件、依據化專案及目標推薦。完成帳號安全與資料復原，補上驗收報告
P4 一次性復原碼、密碼變更、其他裝置登出、個人隱私、附件與本機備份復原、選用背景提醒。最終 Web 驗收與交付。Google 與 AI 外部設定未授權
P5-P7 本機 OCR、AI 證據驗證、製作中心十份樣本及 Web 完整回歸紀錄。以 TRACE_PRODUCT_STATUS.md 的缺口接續，真實文字與圖片生成、Google OAuth、雲端及實機未驗證。保留 Gemini 402，不推送部署
