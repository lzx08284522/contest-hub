# Google CalDAV + OAuth 2.0 設定指南 (CALDAV_SETUP.md)

1. 確認專案根目錄已有 `credentials.json`（Google OAuth 2.0 電腦版應用程式憑證）。
2. 在 Google 日曆建立 5 個專用行事曆（不修改原有私人行事曆）：
   - `Contest Hub－全部競賽`
   - `Contest Hub－國中競賽`
   - `Contest Hub－高中競賽`
   - `Contest Hub－高職競賽`
   - `Contest Hub－電子科競賽`
3. 將 5 個日曆 ID 填入 `.env` 的 `GCAL_ID_*`。
4. 首次本機授權會開啟瀏覽器完成 OAuth 2.0 同意流程並產生 `token.json`（已列入 `.gitignore`），不會詢問 Google 帳號密碼。
5. **Testing 狀態限制**：若 Google Cloud OAuth 同意畫面處於 Testing 狀態，Refresh Token 約 7 天失效，不可假設可永久用於 GitHub Actions；長期自動化請先將 OAuth 發布或暫時於 Actions 保留 ICS 訂閱檔更新。
