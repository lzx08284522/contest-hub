# 全國高中職升學競賽整合網站（Contest Hub）

這是一個給高中職學生（包含普通型高中與技術型高中／高職）使用的全國性升學競賽資訊整合平台，使用 **Python、Flask、SQLite、requests、BeautifulSoup、Bootstrap 5（CDN）** 建置。

> **免責提醒**：本網站整理的競賽日期與升學關聯說明**僅供參考，請以主辦單位及當年度招生簡章為準**。

---

## 專案結構

```text
contest-hub/
├── .github/workflows/
│   └── update.yml         # GitHub Actions 每日排程自動更新工作流程
├── data/
│   ├── catalog.csv        # 全國高中職年度競賽目錄（含 50 筆官方網址、電子科標籤與常態月份）
│   └── manual.csv         # 手動補登／人工校對截止日的競賽資料（deadline_source=manual）
├── docs/                  # GitHub Pages 靜態網站根目錄（純 HTML/JS/Bootstrap）
│   ├── index.html         # 靜態版列表頁
│   ├── contest.html       # 靜態版詳細頁（支援瀏覽器端產生單筆 .ics 下載）
│   ├── app.js             # 前端讀取 contests.json、篩選排序與防 XSS 渲染邏輯
│   ├── style.css          # 靜態頁樣式微調
│   └── data/
│       ├── contests.json  # 完整競賽資料（含 version=1，並作為 Actions 長期資料來源）
│       ├── upcoming.json  # 精簡版最近 5 筆未截止競賽（給 ESP32 使用）
│       └── contests.ics   # 全部未截止競賽的 iCalendar 訂閱檔
├── app.py                 # 本機 Flask 備案網站（列表、詳細頁、手動新增、/api/upcoming）
├── crawler.py             # 競賽爬蟲（含 robots.txt 檢查、請求間隔、民國/西元日期解析、CSV 匯入）
├── db.py                  # SQLite 資料表初始化、欄位遷移與 upsert 操作
├── export.py              # 資料回填（--restore）、manual.csv 合併與匯出 JSON / ICS
├── rules.py               # 高中／高職分類規則、判斷依據記錄與升學關聯說明
├── sample.csv             # 範例資料（手動匯入備案測試用）
├── requirements.txt       # 主要 Python 套件固定版本
├── templates/             # Flask 版 HTML 模板
└── tests/
    ├── conftest.py        # pytest 共用暫存資料庫與測試用戶端
    ├── test_app.py        # Flask 網站路由、表單驗證與 /api/upcoming JSON 測試
    ├── test_crawler.py    # 日期解析、upsert 重複寫入、robots.txt 與失敗容錯測試
    ├── test_export.py     # export.py JSON 結構、upcoming.json、.ics 與 manual.csv 測試
    └── test_rules.py      # 高中／高職分類、判斷依據與免責聲明測試
```

---

## Windows 安裝步驟

建議使用 Windows 10/11 與 Python 3.10 以上版本。於 PowerShell 切換到專案資料夾：

```powershell
cd D:\專題\contest-hub
```

### 1. 建立並啟用虛擬環境

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> 若使用 MSYS2 / UCRT64 環境的 Python，虛擬環境執行檔位於 `.\.venv\bin\python.exe`。

### 2. 安裝相依套件

```powershell
pip install -r requirements.txt
```

---

## 執行方式

### 1. 執行爬蟲（抓取真實官方競賽公告）

```powershell
python crawler.py
```

每次執行會逐一檢查 `robots.txt`、間隔至少 2 秒送出請求，並在終端機印出各來源的**新增／更新筆數**與**失敗訊息**（單一來源失敗不會中斷其他來源）。

### 2. 匯入範例資料或自訂 CSV（選用／手動備案）

```powershell
python crawler.py sample.csv
```

> **提示**：官方公告列表頁大多只列出「公告發布日」，不含明確的「報名截止日」。若想測試網站的「只顯示尚未截止」與「倒數天數」功能，可先匯入 `sample.csv`，或到網站上的「手動新增競賽」頁面補登截止日。

### 3. 啟動 Flask 網站

```powershell
python app.py
```

啟動後於瀏覽器開啟 `http://127.0.0.1:5000`：
- `/`：競賽列表（可依高中／高職、類別、關鍵字篩選，切換「只顯示尚未截止」與排序）
- `/contest/<id>`：競賽詳細頁（查看摘要、升學關聯、系統分類判斷依據與官方連結）
- `/add`：手動新增競賽頁面（含欄位驗證與重複連結阻擋）
- `/api/upcoming`：回傳尚未截止競賽的 JSON（預留給 ESP32、Google 日曆等後續階段串接）

### 4. 執行自動化測試（pytest）

```powershell
pytest -v
```

測試過程會使用獨立的暫存 SQLite 資料庫，不會影響正式的 `contests.db`。

---

## 資料來源與爬取合規說明

本專案在新增任何來源前，皆先確認目標網站的 `robots.txt` 與公開授權／使用條款，僅擷取標題、日期、網址與簡短列表摘要並連回官方原頁面：

| 來源名稱 | 網址 | robots.txt / 條款檢查結果 | 狀態 |
| --- | --- | --- | --- |
| 勞動部技能檢定中心－競賽最新消息 | `https://www.wdasec.gov.tw/News.aspx?n=BD34663BD4EC9F4C&sms=535E01AC52EFB5A7` | 無 `robots.txt`（HTTP 404）；網站具「政府網站資料開放宣告」 | 已啟用（分頁 2 頁） |
| 全國高級中等學校技藝競賽（工業類／商業類） | `https://sci-me.k12ea.gov.tw/Contest/ContestAnnounList?c_class=1` | `robots.txt` 允許爬取（`can_fetch=True`） | 已啟用 |
| 國立臺灣科學教育館－科展資訊管理系統 | `https://twsf.ntsec.gov.tw/News.aspx?lang=1` | 無 `robots.txt`（HTTP 404）；「政府網站資料開放宣告」明定無償非專屬供公眾使用 | 已啟用（分頁 2 頁） |
| APCS 大學程式設計先修檢測－檢測公告 | `https://apcs.csie.ntnu.edu.tw/index.php/news/` | `robots.txt` 允許爬取（僅禁止 `/wp-admin/`），需附帶正確 `User-Agent` | 已啟用（分頁 2 頁） |
| 智慧鐵人創意競賽－最新消息 | `https://ironman.creativity.edu.tw/` | `robots.txt` 允許爬取（`can_fetch=True`） | 已啟用 |
| 資安技能金盾獎－最新消息 | `https://csc.nics.nat.gov.tw/news.aspx` | 無 `robots.txt`（HTTP 404） | 已啟用 |
| 全國學生音樂比賽－最新消息 | `https://web.arte.gov.tw/music/News_M/NewsList.asp` | 無 `robots.txt`（HTTP 404） | 已啟用 |
| 全國學生美術比賽－最新消息 | `https://web.arte.gov.tw/NSAC/index_news.aspx` | 無 `robots.txt`（HTTP 404） | 已啟用 |
| 教育部國教署－即時新聞 | `https://www.k12ea.gov.tw/Tw/News/K12eaNewsLlist?...` | 允許 `/Tw/`，`Crawl-delay: 120`；程式遵守 120 秒間隔且限 1 頁 | 已啟用（遵守 120s 延遲） |

### 為什麼有些網站不爬或改用目錄追蹤？

1. **中學生網站（`https://www.shs.edu.tw/`，小論文／閱讀心得寫作比賽）**  
   其 `robots.txt` 明確設定 `User-agent: *` 與 `Disallow: /`，**禁止爬蟲存取**。為遵守網站規範，本專題不爬取該站，改由 `data/catalog.csv` 與 `data/manual.csv` 追蹤。
2. **技術型高中群科課程推動工作圈（`https://vtedu.k12ea.gov.tw/nss/p/0603`，專題實作及創意競賽）**  
   經檢視 `/nss/s/main/p/0603` 與 `/nss/preload` 後，該頁清單仍須執行前端 JavaScript（`/nss/core?v=3`）才能載入；若在 GitHub Actions 引入 Playwright + Chromium 會大幅增加建置時間與相依複雜度，故改列於 `data/catalog.csv` 與 `data/manual.csv` 追蹤。
3. **教育部國教署（`https://www.k12ea.gov.tw/`）**  
   其 `robots.txt` 設定 `Crawl-delay: 120` 秒，因此爬蟲程式會嚴格等待 120 秒並限制最多僅抓 1～2 頁且不另抓內頁，確保整體 GitHub Actions 流程在 15 分鐘內完成。

---

## 如何新增爬蟲來源（含 F12 找 CSS Selector 教學）

`crawler.py` 採用 `SOURCES` 清單設定架構，只要在 `SOURCES` 中新增一個字典，不用修改核心爬蟲程式就能擴充來源：

### 步驟 1：先確認 `robots.txt`
在瀏覽器網址列輸入 `https://目標網域/robots.txt`（例如 `https://example.edu.tw/robots.txt`），確認沒有 `Disallow` 擋住你要爬的列表頁。

### 步驟 2：用瀏覽器 F12 找出 CSS Selector
1. 用 Chrome 或 Edge 開啟目標競賽公告列表頁。
2. 在**其中一筆競賽標題**上按右鍵 → **「檢查」**（或按 `F12` 開啟開發者工具，點選左上角箭頭圖示再點標題）。
3. 觀察右側／下方的 HTML 結構，找出這 4 個位置：
   - **每一筆競賽的外層容器（`item`）**：通常是一列 `<tr>` 或一個 `<li>` 或 `<div class="news-item">`。
   - **標題文字元素（`title`）**：容器內包含競賽名稱的標籤，例如 `a` 或 `td a`。
   - **連結元素（`link`）**：有 `href="..."` 屬性的 `<a>` 標籤，例如 `a`。
   - **日期元素（`date`）**：容器內顯示日期的標籤，例如 `span.date` 或 `td[data-title='發布日期']`。
4. 你可以在 F12 的 **Console（主控台）** 輸入以下指令即時驗證 selector 是否選對：
   ```js
   document.querySelectorAll("div.NewsBox ul li.NewsBar")
   ```
   若回傳的數量跟畫面上的公告筆數一致，就代表 `item` 的 selector 正確！

### 步驟 3：加入 `crawler.py` 的 `SOURCES`

```python
{
    "name": "來源顯示名稱",
    "url": "https://example.edu.tw/news",
    "item": "ul.news-list li",     # 每筆競賽容器
    "title": "a",                  # 標題元素
    "link": "a",                   # 連結元素
    "date": "span.date",           # 日期元素（沒有可省略）
    "date_type": "published",      # 若網站顯示的是公告日請填 published；若為截止日請省略或填 deadline
    "organizer": "主辦單位名稱",
}
```

---

## 資料表欄位說明（`contests`）

| 欄位名稱 | 型別 | 說明 |
| --- | --- | --- |
| `id` | `INTEGER` | 主鍵，自動遞增 |
| `title` | `TEXT` | 競賽或公告標題（必填） |
| `organizer` | `TEXT` | 主辦單位 |
| `url` | `TEXT` | 官方原始網址（`UNIQUE`，供去重與 upsert 更新） |
| `deadline` | `TEXT` | 截止日期 `YYYY-MM-DD`（抓不到或未公布存 `NULL`） |
| `published_at` | `TEXT` | 官方公告日期 `YYYY-MM-DD` |
| `level` | `TEXT` | 適用學制：`高中` / `高職` / `高中高職皆可` / `未分類` |
| `level_reason` | `TEXT` | 學制分類的關鍵字判斷依據（除錯與人工覆核用） |
| `category` | `TEXT` | 類別標籤：`技藝/技能` / `科學展覽` / `程式/資訊` / `專題/創意` / `一般競賽` |
| `admission` | `TEXT` | 升學關聯說明（一律附帶「僅供參考，請以當年度簡章為準」） |
| `summary` | `TEXT` | 競賽摘要（最多保留 300 字） |
| `source` | `TEXT` | 資料來源名稱（爬蟲來源、`手動/CSV`、`manual.csv` 或 `手動新增`） |
| `deadline_source` | `TEXT` | 截止日來源：`auto`（自動擷取）或 `manual`（手動／`manual.csv`） |
| `created_at` | `TEXT` | 建立時間（預留擴充用） |
| `updated_at` | `TEXT` | 最後更新時間（預留擴充用） |

### `/api/upcoming` JSON 格式範例

支援選填參數 `?limit=5`（最多 50）與 `?level=高職`：

```json
{
  "count": 1,
  "generated_at": "2026-12-08",
  "disclaimer": "僅供參考，請以當年度簡章為準",
  "items": [
    {
      "id": 1,
      "title": "全國高級中等學校技藝競賽（範例）",
      "organizer": "教育部（範例）",
      "url": "https://example.com/a",
      "deadline": "2027-03-15",
      "days_left": 97,
      "published_at": null,
      "level": "高職",
      "category": "技藝/技能"
    }
  ]
}
```

---

## GitHub Pages 靜態網站 + GitHub Actions 自動更新

除了本機的 Flask 版本外，本專題提供免伺服器費用的 **GitHub Pages 靜態網站** 與 **GitHub Actions 每日自動排程更新**：

### 系統架構圖

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ GitHub Actions（每日台灣時間 07:00 = UTC 23:00，或手動 workflow_dispatch） │
│  1. export.py --restore      ← 讀回既有 docs/data/contests.json 到 SQLite │
│  2. crawler.py               ← 禮貌爬取各官方來源（失敗不中斷、過濾雜訊）   │
│  3. export.py --merge-catalog← 合併 data/catalog.csv（不覆蓋已有截止日）     │
│  4. export.py --merge-manual ← 合併 data/manual.csv（manual 截止日優先）    │
│  5. export.py                ← 匯出 JSON 與 .ics（若無資料則保留舊檔）       │
│  6. git commit & push        ← docs/data 有變動才提交                       │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   ▼
                 GitHub Repo (main 分支 /docs 目錄)
                                   │
           ┌───────────────────────┼───────────────────────┐
           ▼                       ▼                       ▼
   GitHub Pages 網頁       Google 日曆訂閱          ESP32（後續階段）
  docs/index.html        docs/data/contests.ics   docs/data/upcoming.json
  docs/contest.html      （以網址訂閱，自動同步）   （極簡 JSON，僅 5 筆）
```

### 資料持久化設計說明

GitHub Actions 每次啟動都是全新的 Ubuntu 環境，不會保留 SQLite 檔案 `contests.db`（也已列入 `.gitignore`）。  
因此本專案將 **`docs/data/contests.json`** 作為跨日保存的長期資料來源：
1. 排程開始時，先執行 `python export.py --restore` 把既有的 `contests.json` 回填進暫存的 `contests.db`。
2. 執行 `crawler.py` 更新最新公告；即使某些來源暫時被擋或逾時，之前已抓到的資料仍保留在資料庫中。
3. 再合併 `data/manual.csv`（以 `url` 為鍵，`deadline_source=manual` 的截止日永遠優先且不會被爬蟲覆蓋）。
4. 最後由 `export.py` 匯出新版靜態檔；若資料庫為空且舊的 `contests.json` 仍有資料，會跳過寫入以免覆蓋成空檔。

### 本機預覽靜態網站

先產生靜態資料檔，再用 Python 內建靜態伺服器開啟 `docs/`（注意：不可直接用檔案總管雙擊 HTML，否則瀏覽器 `file://` 安全限制會擋掉 `fetch('data/contests.json')`）：

```powershell
python export.py
python -m http.server --directory docs 8000
```

開啟瀏覽器前往 `http://127.0.0.1:8000`。

### 如何編輯 `data/manual.csv` 手動補登競賽

針對禁止爬取（如中學生網站）或官網未把報名截止日寫在列表頁的競賽，可直接編輯 `data/manual.csv`（請使用 **UTF-8** 編碼儲存）：

```csv
title,organizer,url,deadline,summary,level,category
競賽名稱,主辦單位,https://官方網址,2027-03-15,競賽摘要說明,高中高職皆可,專題/創意
```

- `title` 與 `url` 為必填；`url` 作為合併唯一鍵，若與爬蟲抓到的網址相同，會以 `manual.csv` 的 `deadline` 為主並標記 `deadline_source=manual`。
- `deadline` 支援 `2027-03-15`（西元）或 `116/03/15`（民國）；尚未公布可留空。
- `level` 可填 `高中`、`高職`、`高中高職皆可`（留空則由 `rules.py` 自動判斷）；`category` 留空也會自動判斷。

### 如何建立 GitHub Repo 並推送

1. 登入 GitHub，點選右上角 **「＋」→「New repository」**，建立名為 `contest-hub` 的公開（Public）儲存庫（免費版帳號只有 Public repo 可直接免費啟用 GitHub Pages）。
2. 在本機專案目錄執行：
   ```powershell
   git init
   git branch -M main
   git add .
   git commit -m "feat: 初始化全國高中職升學競賽整合網站與自動更新流程"
   git remote add origin https://github.com/lzx08284522/contest-hub.git
   git push -u origin main
   ```
   > 若推送時要求驗證，請在彈出的視窗登入 GitHub（或使用 GitHub Personal Access Token）。

### 如何開啟 GitHub Pages

1. 進入 GitHub 上的 `contest-hub` repo，點選上方分頁 **Settings**。
2. 左側選單點選 **Pages**。
3. 在 **Build and deployment → Source** 選擇 **Deploy from a branch**。
4. 在 **Branch** 選擇 **`main`** 分支與 **`/docs`** 資料夾，按下 **Save**。
5. 等待約 1～2 分鐘重新整理頁面，上方會出現你的網站網址：`https://lzx08284522.github.io/contest-hub/`。

### 如何手動觸發 GitHub Actions

1. 進入 repo 上方的 **Actions** 分頁。
2. 若看到啟用工作流程提示，先點選啟用；接著在左側點選 **「每日更新高中職競賽資料」**。
3. 點選右側 **「Run workflow」→ 選擇 `main` 分支 →「Run workflow」** 即可立即執行一次。
4. 確認該 repo 在 **Settings → Actions → General → Workflow permissions** 已允許讀寫（我們也在 `.github/workflows/update.yml` 明確宣告了 `permissions: contents: write`）。

### 如何在 Google 日曆以網址訂閱 `.ics`

1. 開啟電腦版 [Google 日曆](https://calendar.google.com/)。
2. 左側欄找到 **「其他日曆」** 旁邊的 **「＋」**，點選 **「加入日曆網址」**（From URL）。
3. 輸入你的 GitHub Pages `.ics` 訂閱網址：
   ```text
   https://lzx08284522.github.io/contest-hub/data/contests.ics
   ```
4. 點選 **「新增日曆」** 後，Google 日曆便會定期自動同步尚未截止的競賽全天事件（包含前 7 天與前 1 天提醒；單筆競賽也可在詳細頁點選「加入日曆 (.ics)」立即下載匯入）。

---

## 已知限制

1. **公告日與報名截止日差異**：多數政府競賽公告列表僅呈現「公告發布日期」，詳細報名截止日通常寫在 PDF 簡章或內文中，目前爬蟲不會編造截止日，未抓到明確截止日時會存為 `NULL`，可透過 `data/manual.csv` 或本機 `/add` 後台補登。
2. **GitHub Actions 雲端 IP 可能遭來源網站封鎖**：部分台灣政府或大專校院伺服器設有防火牆（WAF），可能會對 GitHub Actions 的雲端機房 IP 回應 `HTTP 403` 或連線逾時。本專案已設定單一來源失敗不中斷，且會保留既有 `docs/data/contests.json` 不被清空，必要時可在本機執行 `crawler.py` + `export.py` 後再 `git push`。
3. **關鍵字分類限制**：`rules.py` 採關鍵字比對，若標題過於簡短或未寫明學制，可能歸為「未分類」，可透過詳細頁的「系統分類判斷依據」檢查並擴充關鍵字。
4. **動態網頁與改版風險**：純 `requests` + `BeautifulSoup` 無法爬取需要執行 JavaScript 才能顯示資料的網站；若來源網站改版修改 HTML class，需重新用 F12 更新 `SOURCES` 的 selector。
5. **升學採計須對照簡章**：各年度四技二專技優甄審／保送與大學特殊選才／個人申請採計職類與名次皆可能調整，**務必以當年度正式簡章為準**。
