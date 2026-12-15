# Trace. 本機開發

## Web First

日常使用請雙擊 START_TRACE.bat。服務會檢查本機 Web 建置與 API，確認 SQLite 及活動目錄可讀後開啟 http://127.0.0.1:8000/ 。第一次選註冊，輸入電子郵件與至少十字元的獨立密碼。本機登入預設有效 24 小時，重新整理或重開會嘗試還原，公用裝置請主動登出。API 文件在 /docs，健康狀態在 /api/v1/health 。使用 CHECK_TRACE.bat 檢查，先保存編輯再執行 STOP_TRACE.bat 或 RESTART_TRACE.bat。這些工具只要求本目錄啟動的服務正常關閉。無法啟動時查看 .trace-private/web.log，請勿分享個人資料。

本機資料保存在 .trace-private/local.sqlite。測試使用暫存資料庫及隨機埠。連線限本機，手機上的 127.0.0.1 指向手機本身。可選擇使用 [Chrome 官方 USB 轉送](https://developer.chrome.com/docs/devtools/remote-debugging/local-server) 於 Android Chrome 連接可信任的開發電腦，手動授權 USB 偵錯，桌面 Chrome 的 chrome://inspect/#devices 設定 Port forwarding，裝置埠 8000 對應 localhost:8000，再於手機開啟 http://localhost:8000/ 。測完關閉轉送並撤銷偵錯授權。尚未實機驗證。未開放區域網路或自動修改防火牆。

## 建置與開發

在 D:\專題\contest-hub 執行下列 PowerShell。舊站與日曆同步不會被啟動。

```powershell
.\.venv312\Scripts\python.exe -m pip install -r services/api/requirements.txt
$env:Path = "$PWD\.ai_cache\sdk\flutter\bin;$env:Path"
$env:PUB_CACHE = "$PWD\.ai_cache\pub"
$env:FLUTTER_SUPPRESS_ANALYTICS = 'true'
# Windows 路徑含中文時，使用暫存英數路徑編譯資源
.\.venv312\Scripts\python.exe build_trace.py
.\START_TRACE.bat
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


## 隔離 Web 驗收

準備測試用中文 WAV 於 .ai_cache/speech-test.wav，使用內容「今天我學習了程式設計」的合成音訊，不使用個人錄音。完成 Web 建置及語音模型安裝後，在專案根目錄執行 .venv312/Scripts/python.exe tests/trace_web_flow.py 。Chromium 使用虛擬音訊裝置，實際進入錄音、轉錄與下載流程。產物在 .ai_cache，請勿提交。這項測試只驗證本機帳號。PGlite 驗證 SQL 政策，未連線至雲端 Supabase。


## 個人 Google Calendar 選配設定

只限經本人同意的 Google 測試專案。Console 的 OAuth Web client 需要精確回呼 http://127.0.0.1:8000/api/v1/google/callback 。由啟動程序的環境提供 TRACE_GOOGLE_CLIENT_ID、TRACE_GOOGLE_CLIENT_SECRET，不要寫入前端、原始碼或版本控制。未設定時使用 ICS。伺服器只允許來自 127.0.0.1:8000 的本機使用者啟動。首次授權會建立專屬次要日曆，再次同步以相同事件 ID 更新。只傳個人日曆內的標題及事件日期時間，不同步照片、筆記或文件。授權後才有外部寫入，請先確認事件清單。遠端不會隨本機刪除，若需要移除遠端資料請在 Google 管理專用日曆與授權。

參考 [Google Web Server OAuth](https://developers.google.com/identity/protocols/oauth2/web-server) 與 [專用日曆權限](https://developers.google.com/workspace/calendar/api/auth)。尚未使用真實帳號驗收。


## 學習歷程製作中心

登入後從歷程頁開啟「學習歷程製作中心」，或在同一瀏覽器前往 http://127.0.0.1:8000/studio/ 。目前限本機同源 Cookie 還原。先篩選專案及日期、選取素材，接著選模板並按「依原文整理章節」。新增、刪除和排序後可更新 PDF 預覽。變更模板僅更換版面顏色，重建章節前會提示，避免直接覆蓋自訂內容。檔案原件保留在私人附件及 ZIP。Word 需要裝置具備對應字型。

每個帳號有一份工作稿。切換作品前請備份草稿 JSON。斷線後已開啟的編輯器會將內容用當次工作階段衍生的金鑰加密保存於裝置，重新連線後同步。離線關頁前請確認保存狀態；重新登入或憑證到期後不能使用舊金鑰。多視窗衝突時請先下載目前稿件。

本機帳號請事先在「帳號安全與資料復原」產生復原碼並離線保管，忘記密碼時由登入頁使用。重設或修改後所有登入失效。無既有復原碼時不會繞過驗證。ZIP 復原只接受同帳號在此次升級後由同一個本機資料庫產生的原始備份，不覆蓋既有紀錄，不能復活已刪除帳號。

生成式功能預設關閉。可使用本機已有的 OpenAI 相容多模態服務，環境變數 TRACE_LOCAL_MODEL 與 TRACE_LOCAL_PORT（預設 8080）。另一種選擇是後端 TRACE_OPENROUTER_KEY，只允許 openrouter/free。透過啟動程序的環境注入，不讀取前端設定。供應者需能輸出 JSON，後端需安裝 services/api/speech-requirements.txt 中的 OpenCC。Windows 文字辨識選配套件在 services/api/ocr-requirements.txt，另需系統已有繁中 OCR。沒有推論服務時仍可製作及匯出。禁止傳送未經同意的學生資訊。
