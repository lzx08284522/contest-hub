# Trace. 本機開發

在 D:\專題\contest-hub 執行下列 PowerShell。舊站與日曆同步不會被啟動。

```powershell
.\.venv312\Scripts\python.exe -m pip install -r services/api/requirements.txt
$env:Path = "$PWD\.ai_cache\sdk\flutter\bin;$env:Path"
$env:PUB_CACHE = "$PWD\.ai_cache\pub"
$env:FLUTTER_SUPPRESS_ANALYTICS = 'true'
# Windows 路徑含中文時，使用暫存英數路徑編譯資源
.\.venv312\Scripts\python.exe build_trace.py
.\.venv312\Scripts\python.exe -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

同一來源提供 [Flutter Web](http://127.0.0.1:8000/)、[健康檢查](http://127.0.0.1:8000/api/v1/health) 及 [OpenAPI](http://127.0.0.1:8000/docs)。按 Ctrl+C 停止。SDK 未納入 Git，其他工作站須自行安裝 Flutter stable 和 Python 3.12。Android 模擬器偵錯時預設使用 10.0.2.2 轉至開發機。實機請以 --dart-define=TRACE_API=https://已核准後端 指定 HTTPS 網址。只在 debug 開放模擬器 HTTP。

## 測試帳號與 Supabase

預設 local，使用專案私有 .trace-private/local.sqlite，註冊僅供本機測試，請不要輸入真實敏感資料。請以兩個虛構信箱在獨立瀏覽器工作階段測試。憑證只保留於客戶端記憶體，重新整理後需再次登入。

雲端驗證須先由管理者建立 Supabase 測試專案，檢查地區及資料政策、啟用 Email 登入，在 SQL Editor 審查及套用 database/migrations/001_trace.sql。只對獨立測試專案執行一次。設定後端程序環境 TRACE_AUTH=supabase，SUPABASE_URL 與 SUPABASE_PUBLISHABLE_KEY。不要使用 service role。啟用後由 Auth 驗證本人，資料暫存本機獨立 supabase.sqlite；PostgreSQL 與 Storage 切換前仍需完成雲端資料層驗收。

## 裝置驗證

Android Studio 安裝 Android SDK、Platform Tools 與模擬器後，執行 flutter doctor -v 並由使用者確認授權條款。於 apps/mobile 執行 flutter devices，再執行 flutter run -d 裝置代號。iOS 需 macOS、Xcode、簽署團隊及裝置權限。本機不自動接受授權或建立外部帳號。

已完成 Web 建置時直接雙擊 start_trace.bat，首次使用請註冊測試帳號。首頁「快速紀錄」會暫存新草稿。儲存後在歷程頁開啟紀錄右側選單，上傳照片、WAV、PDF、DOCX 或純文字，下載附件或選照片產生繁中 PDF、Word。個人頁可下載 ZIP。ZIP 包含敏感原始資料，請妥善保管。

執行 node tests/trace_rls.mjs 前，請先執行 npm install --prefix .ai_cache/pg @electric-sql/pglite。此測試只在本機暫存 PostgreSQL 內執行。

## 離線中文轉錄

本機已安裝選配套件。其他工作站可在 .venv312 執行 python -m pip install -r services/api/speech-requirements.txt，從 [Vosk 官方模型庫](https://alphacephei.com/vosk/models) 下載 vosk-model-small-cn-0.22，解壓至 .ai_cache/vosk-model-small-cn-0.22，確認 am、conf 和 graph 在此目錄下。錄音使用 16 kHz、16 位元單聲道 WAV。開啟紀錄右側選單，可拍照、錄音或轉錄已有音檔。轉錄只在後端執行，不傳外部服務。若不授予麥克風權限，仍可上傳檔案。

文字整理目前採原句摘錄與明示能力詞，不宣稱是 LLM。新建議經 Pydantic 結構檢查、保留輸入及模型版本，使用者確認後才採用。Gemini HTTP 402 停用。備選 [Cloudflare Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/) 有每日免費配額，但涉及外部帳號與學生資料傳輸，尚未開通或傳送。未取得個資處理同意前應維持本機處理。
