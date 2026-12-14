# Trace. 架構與資料邊界

學生從探索找到機會，將參與狀態與個人事件存入帳號，記錄實際經歷，核對 AI 建議，最後選擇證據與紀錄產生作品。未參加的機會不自動生成經歷。

```mermaid
flowchart LR
  Flutter --> API[FastAPI /api/v1]
  API --> Auth[Supabase Auth]
  API --> Private[PostgreSQL RLS]
  API --> Files[Private Storage]
  API --> Jobs[AI 與 STT]
  API --> PDF[既有排版引擎與 DOCX]
  Official[官方公告] --> Crawler[既有爬蟲與驗證]
  Crawler --> Public[已公開 JSON 和 ICS]
  Public --> API
  Public --> Legacy[既有 Flask 與 Pages]
```

## 遷移與隔離

原站繼續獨立運行。新服務本機測試採獨立 SQLite，與舊站資料庫和金鑰隔離。Supabase 連線需伺服器驗證 Auth 身分，所有權以驗證結果決定。雲端 migration 需先在測試專案驗證 RLS。目錄按功能逐步新增，保留既有 Python 模組原路徑。

公開機會只接收已核對快照；不得直接發布本機獨有資料。私人證據置於使用者專屬路徑，下載重新驗證所有權。正式部署前須確認 RLS、短效簽名、檔案刪除與備份保留政策。預設不傳送敏感素材給外部模型。額度耗盡或分析失敗時保留原文。

## ERD

```mermaid
erDiagram
  auth_users ||--|| profiles : owns
  profiles ||--o{ projects : owns
  profiles ||--o{ records : owns
  projects o|--o{ records : groups
  records ||--o{ evidence : includes
  records ||--o{ record_revisions : versions
  records ||--o{ ai_jobs : requests
  records ||--o{ record_tags : has
  tags ||--o{ record_tags : labels
  sources ||--o{ opportunities : verifies
  opportunities ||--o{ enrollments : receives
  profiles ||--o{ enrollments : tracks
  profiles ||--o{ calendar_events : schedules
  records o|--o{ calendar_events : documents
  opportunities o|--o{ calendar_events : concerns
  profiles ||--o{ goals : plans
  profiles ||--o{ exports : produces
  profiles ||--o{ notifications : receives
```

## API 契約

FastAPI 的 /openapi.json 列出實際支援操作，/docs 提供互動文件。預定 /api/v1 下的 auth、profile、projects、records、evidence、calendar、opportunities、enrollments、goals、tags、notifications、exports 及 AI 任務各自分離。清單只傳回登入者的資料。未登入回 401，跨帳號查詢回 404，欄位無效回 422，限流回 429。不得把 bearer token、檔案內容或原始例外寫入錯誤回應。
