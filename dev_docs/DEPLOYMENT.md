# Contest Hub 網站啟動與部署

## Windows 本機

第一次安裝請先準備 Python 3.12，在專案內執行 setup.bat。它只在專案的 .venv312 安裝套件，並安裝 Playwright Chromium。已有環境可直接雙擊 start.bat，開啟 [競賽探索](http://127.0.0.1:5050/) 或 [儀表板](http://127.0.0.1:5050/dashboard)。結束時在啟動視窗按 Ctrl+C。若連接埠已被使用，先確認現有網站或設定 PORT 後重開。

首次啟動時，空 SQLite 會從公開 JSON 建立資料。既有本機資料會保留。搜尋、推薦與行事曆使用本機資料，收藏與個人偏好依瀏覽器、主機和連接埠分開保存。管理頁 /admin/search 讀取公開快照的稽核與本機額度，需設定 ADMIN_UPDATE_TOKEN。管理更新端點只回覆受理，實際更新由排程執行。

沒有金鑰時，學習歷程以原文排版。若使用 Gemini，先確認資料處理同意、供應商帳戶額度及保留政策。預覽與下載連結一小時後失效，舊檔在下次進入工作室時清理。避免公開連結。正式提供多人使用前應加入登入、檔案擁有者檢查和反向代理流量限制。

## 免費靜態前端

取得授權後才將 main 分支的 docs 設為 GitHub Pages 來源。先用子路徑測試搜尋、收藏、行事曆、ICS 下載和離線重新整理。Pages 單獨運作不處理私人上傳。若日後有 HTTPS 後端，在 dashboard.html 與 favorites.html 的 contest-backend meta 內填入後端根網址。沒有設定時隱藏工作室入口。

## Flask 後端

建議先在自有主機以單程序 Waitress 執行。Docker 建置指令為 docker build -t contest-hub . 。授權後可用 docker run --rm -p 127.0.0.1:5050:5000 contest-hub 在本機驗證。容器預設 CONTEST_PUBLIC=1，停用手動新增及更新，AI 採離線模式，僅包含程式與公開資料。不要將本機 .env、Google 憑證、資料庫或私人檔案加入映像。正式對外前需 HTTPS、存取控制及容量測試。採用外部模型時，額度檔需持久保存並使用單程序。每次更新公開快照後重新建置容器以保持資料一致。

## 每日更新與復原

Actions 設定 UTC 23 時，即台灣時間每日 07 時，執行時間可能延遲。流程保存七天的 previous-public-data 公開備份，回填 SQLite，輪替五個來源，排除未提供日期的新資料，合併人工資料，再核對網址、ID、日期、JSON、ICS 與完整測試。失敗時不進入發布步驟，線上維持前一版。若需回復已發布內容，將前一版備份解壓到獨立工作目錄，比較 docs/data，執行 python -m discovery.verify_exports 及測試，取得授權後才發布。

預設不推送。只有 main 分支且 GitHub 變數 CONTEST_PUBLISH 設為 true 才允許自動發布。另行授權並設定 CONTEST_GCAL 才啟用指定 Google 日曆同步。未授權時不要設定這兩項。可直接在行事曆頁下載 ICS 自行匯入。

## 驗收範圍

本機已驗證 Waitress、手機與桌面 Chromium、Pages 子路徑、離線快取、實際中文 PDF 和網頁資料。Docker 建置、Actions 雲端執行、正式網域、真實 Gemini 與 Tavily、Google Calendar 寫入及實體手機安裝仍待驗證。未執行正式部署。
