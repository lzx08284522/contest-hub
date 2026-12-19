# Trace. 一次性外部設定

2026-12-20 已確認 OpenRouter 金鑰可用。此次限流、逾時及 JSON 失敗由開發端追蹤，無須重新申請或加值。

本機手動製作、OCR、PDF、Word 與 ICS 可直接使用。以下服務各自獨立。請不要在對話、前端、截圖或 Git 放入金鑰或授權碼。無須購買額度。

## 本機設定檔

以記事本開啟 D:\專題\contest-hub\.trace-private\services.env。只填要啟用的項目，每行一項，使用 UTF-8。此檔受 Git 忽略，仍是本機明文，請限制檔案存取。環境變數優先。存檔後執行根目錄 RESTART_TRACE.bat。不要修改舊版 .env。

## 1　OpenRouter 已完成設定，以下僅供日後換機

2026-12-19 驗證金鑰成功，文字模型已有真實輸出。圖片請求限流，無需重新設定或購買服務。

1. 登入 [OpenRouter Keys](https://openrouter.ai/settings/keys)，建立 Trace 專用金鑰，保留免費方案，拒絕儲值及自動加值。若帳號要求付款，請停止。
2. 把金鑰只填在上述檔案的 TRACE_OPENROUTER_KEY= 後面。模型可以不填。要切換時可分別指定 TRACE_TEXT_MODEL=z-ai/glm-5.3:free 和 TRACE_VISION_MODEL=nvidia/nemotron-3.5-super-vl:free。名稱須以 :free 結尾，其他設定回到 openrouter/free。
3. 重啟後登入，進入製作中心的安全設定，依本人意願允許免費雲端模型並儲存。每次傳送仍需勾選。照片、附件和補充內容可能包含他人資料，請先取得同意或去識別化。
4. 顯示剩餘額度只代表讀到設定。真正成功的判準是合成文字和圖片測試都通過、回傳可核對引文，並能在製作中心確認草稿。這些測試由開發端執行。

[免費模型與限制](https://openrouter.ai/collections/free-models/) 列示未購額度的免費模型每分鐘 20 次、每日 50 次，仍受供應量與帳號限制。本機服務每個 provider 每台北日最多 8 次製作請求，包含失敗。品質測試另計兩個外部請求。[備援](https://openrouter.ai/docs/guides/routing/model-fallbacks) 使用同一請求內的免費路由，拒絕資料收集，沒有相容供應商時保留原稿。缺少本項會阻擋真實生成、視覺理解及 AI 選材的驗收。

## 2　個人 Google Calendar

1. 在 [Google Cloud Console](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com) 建立或選用測試專案並啟用 Calendar API。依 [官方配額](https://developers.google.com/workspace/calendar/api/guides/quota) 使用免費範圍，不啟用計費。
2. 在 [Google Auth Platform](https://console.cloud.google.com/auth/clients) 設定品牌及聯絡信箱，外部測試模式下只加入自己的測試帳號。授權範圍為 openid 與 https://www.googleapis.com/auth/calendar.app.created。
3. 建立 Web 應用程式 OAuth 用戶端。重新導向 URI 精確填入 http://127.0.0.1:8000/api/v1/google/callback 。把 Client ID 和 Secret 分別填到 services.env 的 TRACE_GOOGLE_CLIENT_ID= 和 TRACE_GOOGLE_CLIENT_SECRET=，重啟。
4. 確認願意寫入專用日曆後，使用本機測試帳號，從日曆選 Google Calendar 並完成本人授權。成功時只會在 Trace. 專用日曆新增或更新所選帳號的事件，不刪除既有私人行事曆。這是手動單向同步，後續同步可能需要再次授權。

缺少本項阻擋真實同步，不影響 ICS。尚未對私人帳號執行同步。

## 3　Supabase 獨立測試專案

1. [申請帳號](https://supabase.com/dashboard) 並建立空白測試專案，只選 [Free](https://supabase.com/pricing)，確認地區和資料政策。若需要升級不必繼續。
2. 啟用 Email 驗證並使用自己的測試信箱完成驗證。從 Connect 和 [API Keys](https://supabase.com/docs/guides/getting-started/api-keys) 取得專案 URL 與 publishable key，勿使用 service_role、secret key 或資料庫密碼。
3. 僅在獨立測試程序環境設定 SUPABASE_URL、SUPABASE_PUBLISHABLE_KEY、TRACE_AUTH=supabase。不要把這三項放到本機 8000 試用服務或 services.env。授權開發端在空白測試專案套用 database/migrations/001_trace.sql 與 database/migrations/002_studio.sql 前，請確認目標專案沒有私人資料。無須自行執行 SQL。
4. 雲端通過條件為本人信箱驗證後，兩個身分的讀寫及私人附件隔離均經開發端確認。現有 Supabase Auth 模式仍使用獨立 supabase.sqlite。正式 PostgreSQL 與 Storage 資料層切換、身分對應和遷移演練屬開發待辦，不能只靠設定完成。

缺少此項阻擋雲端驗收，不影響本機 SQLite。未授權前不建立雲端資源或上傳私人備份。

## 4　瀏覽器與裝置權限

本人使用的瀏覽器可在網址列網站設定允許通知、相機或麥克風，無需帳號或費用。[網站權限說明](https://support.google.com/chrome/answer/114662)。作業系統也須允許該瀏覽器。預期錄音及拍攝可使用實體裝置，通知受瀏覽器排程限制，無背景支援時需開啟頁面。實機驗收仍須本人操作。手機的 127.0.0.1 指向手機本身，本機版未開放區網或公開 HTTPS，手機尺寸自動化不代表實體手機通過。
