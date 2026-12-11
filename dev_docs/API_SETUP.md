# API 憑證與環境變數設定指南 (API_SETUP.md)

1. 複製 `.env.example` 為專案根目錄的 `.env`（已列入 `.gitignore`，絕不提交至 Git）。
2. 在 `.env` 填入：
   - `GEMINI_API_KEY`（Google AI Studio 免費額度 API Key）
   - `TAVILY_API_KEY`（Tavily 免費方案 API Key）
   - `GCAL_ID_ALL`、`GCAL_ID_JUNIOR`、`GCAL_ID_SENIOR`、`GCAL_ID_VOCATIONAL`、`GCAL_ID_ELECTRONICS`（五個專用 Google 行事曆 ID）
   - `ADMIN_UPDATE_TOKEN`（自訂隨機字串，保護 `/api/admin/refresh`）
3. 將 Google Cloud Console 下載的 OAuth 2.0 電腦版應用程式憑證放於專案根目錄，命名為 `credentials.json`（已列入 `.gitignore`）。
4. 執行設定檢查（不消耗 API 額度）：
   ```powershell
   .\.venv\bin\python.exe health_check.py
   ```
5. 確認無誤後執行最小真實煙霧測試：
   ```powershell
   .\.venv\bin\python.exe health_check.py --live
   ```
