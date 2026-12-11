# Contest Hub — 專案規格書 (PROJECT_SPEC.md)

## 1. 專案目標
建立專為台灣國中、高中、高職學生設計的 AI 升學競賽整合平台（學校專題，不含金流、訂閱或複雜會員系統）。

## 2. 核心功能
- AI 主動搜尋全台升學相關競賽（混合架構：固定爬蟲 + Search API / 網路搜尋 + AI 分析）
- AI 解析官方公告及 PDF 簡章，擷取報名截止日、參加資格、多階段時程
- AI + Rule-Based 混合分析升學關聯性（A/B/C/D 四級）
- 自動更新競賽資料庫與智慧去重（考量名稱、主辦單位、年度、URL）
- 內建行事曆檢視（月/週/列表、事件色標）、五份分流 `.ics` 與 Google Calendar 同步
- 個人化競賽推薦（LocalStorage，免登入）
- ESP32 精簡 JSON (`upcoming.json` / `/api/upcoming`) 串接
- 附加功能：AI 學習歷程 PDF 產生器（上傳照片 + 輸入心得 → 一鍵生成 A4 繁體中文 PDF，目標 ≤ 4 MB）

## 3. 階段規劃
- Stage A～D：國中分類、五份分流 ICS、Google Calendar 同步、爬蟲重試與狀態監控（已完成）
- Stage E：AI 核心引擎 (`ai/`)
- Stage F：AI 主動搜尋全台競賽 (`discovery/`)
- Stage G：AI 競賽資料分析與簡章解析 (`parsers/` + DB migration)
- Stage H：網站內建行事曆與個人化推薦
- Stage I：AI 學習歷程 PDF 產生器 (`/portfolio` + `portfolio/`)
- Stage J：UI 統一導覽、Dashboard、深淺色模式、PWA
- Stage K：GitHub Actions 擴充、Dockerfile 與雙部署整合
