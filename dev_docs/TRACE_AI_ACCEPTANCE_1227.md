# Trace. 2026-12-27 外部服務與 Web 驗收

## OpenRouter

本機日期為 2026-12-27。從私密 services.env 載入設定，沒有輸出金鑰。OpenRouter /key 回應 200，帳戶標示為免費層，usage_daily=0，但實際推論端點仍由供應商回傳限流。

免費模型目錄回應 200，共找到 14 個 :free 模型。可視覺輸入的候選包含 particle、NVIDIA Nemotron 及 Gemma。

使用合成文字及合成 PNG 各執行一次真實請求，兩者皆回應 HTTP 429。沒有重試、沒有使用付費模型、沒有把結果標示為成功。結果保存於 .ai_cache/real-ai-1227。

## Web 實際驗收

8000 埠合成帳號測試通過。專案管理、升學分析、隱私、提醒、備份、復原、過期 Session 重新登入、PDF/Word 匯出及十份成果樣本均通過。無障礙測試涵蓋明暗模式與多個路由，結果保存於 .ai_cache/axe-final.log。

## 工具限制

目前 Windows PATH 找不到 Flutter 或 Dart，搜尋既有常見安裝位置也沒有找到 SDK。Flutter Analyze、Widget Test 及 Web Release Build 因 SDK 缺失未執行，沒有虛構結果。Google OAuth 與 Supabase Dashboard 需要本人帳號登入或驗證，本輪沒有修改私人行事曆、建立雲端專案或上傳資料。
