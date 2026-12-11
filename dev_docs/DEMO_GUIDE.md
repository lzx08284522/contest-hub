# Contest Hub 專題展示操作指南 (DEMO_GUIDE.md)

1. **本機啟動 Flask（含 AI 學習歷程與手動新增）**：
   - 執行 `start.bat`（Windows）或 `./start.sh`（Linux）
   - 開啟 `http://127.0.0.1:5000`（競賽列表）與 `http://127.0.0.1:5000/portfolio`（AI 學習歷程 PDF 產生器）
2. **本機預覽 GitHub Pages 靜態版（含內建行事曆、個人化推薦與 PWA）**：
   - 執行 `.\.venv\bin\python.exe -m http.server --directory docs 8000`
   - 開啟 `http://127.0.0.1:8000`、`calendar.html`、`settings.html`
3. **執行自動化測試**：
   - 執行 `test.bat` 或 `.\.venv\bin\python.exe -m pytest -v`
4. **檢查 API 設定狀態（零額度消耗）**：
   - 執行 `.\.venv\bin\python.exe health_check.py`
