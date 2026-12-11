# AGENTS.md — Contest Hub 開發指引

## 專案概述
**Contest Hub（全國升學競賽整合平台）** 是專為台灣國中、高中、高職學生設計的 AI 升學競賽整合網站與學習歷程工具，採用 **Python + Flask + SQLite + Bootstrap 5 + GitHub Pages** 雙部署架構。

## 核心規範
1. **不可破壞既有架構**：保留 Flask、SQLite、Bootstrap 5、GitHub Pages (`docs/`) 與 ESP32 (`upcoming.json`) 相容性。
2. **資料安全與隱私**：
   - 禁止將 API Key、Service Account JSON、使用者照片、心得或生成的私人 PDF 放入 `docs/` 或提交至 Git。
   - 開發文件一律放在 `dev_docs/`，禁止放入 `docs/`。
3. **資料真實性原則**：
   - 不得將公告發布日當成報名截止日。
   - 不得虛構競賽日期、獎項或學習歷程經歷。
   - 人工校對資料（`manual.csv`、`deadline_source=manual`）永遠具最高優先權。
4. **合規爬蟲原則**：
   - 遵守 `robots.txt`、請求間隔至少 2 秒、不繞過 CAPTCHA/登入/WAF、單一來源失敗不中斷。
5. **測試與紀錄**：
   - 每完成子任務即更新 `dev_docs/TASKS.md`、`dev_docs/PROGRESS.md`、`dev_docs/NEXT_SESSION.md`。
   - 每完成一個 Stage 執行 `pytest -v`，記錄於 `dev_docs/TEST_REPORT.md`，並建立本機 Git Commit（不自行 Push）。
   - Mock 測試與真實 API 測試分開記錄；缺少外部憑證時標記為 `BLOCKED`。
