# 零付費 API 預算控管說明 (API_BUDGET.md)

本專題以 **NT$0 月費** 為目標，透過 `ai/budget.py` (`APIBudgetManager`) 實施程式端防護：

- **Tavily**：預設 `basic` 模式、每日最多 10 點、每月最多 300 點、24 小時快取。
- **Gemini**：使用環境變數指定之免費額度模型（預設 `gemini-2.5-flash`）、每日最多 50 次、單次任務最多 15 次、結果快取避免重複分析、遇 HTTP 429 停止。
- **降級保障**：API 額度耗盡時，固定爬蟲 (`crawler.py`)、SQLite、`export.py`、5 份 `.ics`、GitHub Pages 與 ESP32 `upcoming.json` 仍可完全正常運作。
- **免責聲明**：程式端限制為安全防護，不得視為服務商帳單的絕對保證；請同步在服務商後台確認免費方案設定。
