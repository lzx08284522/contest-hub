"""SQLite 資料庫管理模組：負責資料表初始化、欄位自動遷移與競賽資料寫入/查詢。"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("contests.db")

# 預留給後續擴充與欄位自動檢查的新增欄位
EXTRA_COLUMNS = {
    "published_at": "TEXT",       # 官方公告日期 YYYY-MM-DD（區分公告日與截止日）
    "level_reason": "TEXT",       # 高中/高職分類判斷依據（方便除錯與檢查）
    "category": "TEXT",           # 競賽類別標籤（例如：技藝/技能、科學展覽、程式/資訊）
    "deadline_source": "TEXT",    # 截止日來源：auto（爬蟲/自動）或 manual（手動/manual.csv）
    "created_at": "TEXT",         # 建立時間
    "updated_at": "TEXT",         # 更新時間
}


def conn():
    """建立並回傳 SQLite 連線，設定 row_factory 方便以欄位名稱取值。"""
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init():
    """建立 contests 資料表，並自動補齊舊版資料庫缺少的欄位。"""
    with conn() as c:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS contests(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                organizer TEXT,
                url TEXT UNIQUE,
                deadline TEXT,          -- 截止日期 YYYY-MM-DD（抓不到或未公布存 NULL）
                published_at TEXT,      -- 官方公告日期 YYYY-MM-DD
                level TEXT,             -- 高中 / 高職 / 高中高職皆可 / 未分類
                level_reason TEXT,      -- 判斷依據（記錄命中的關鍵字，方便除錯）
                category TEXT,          -- 類別標籤
                admission TEXT,         -- 升學關聯說明（僅供參考，請以當年度簡章為準）
                summary TEXT,
                source TEXT,
                deadline_source TEXT,   -- 截止日來源：auto / manual
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # 若原本已有舊版 contests.db，補上缺少的新欄位
        existing_cols = {
            r["name"] for r in c.execute("PRAGMA table_info(contests)").fetchall()
        }
        for col_name, col_type in EXTRA_COLUMNS.items():
            if col_name not in existing_cols:
                c.execute(f"ALTER TABLE contests ADD COLUMN {col_name} {col_type}")


def upsert(row: dict) -> str:
    """依 url 新增或更新一筆競賽資料，回傳 'inserted' 或 'updated'。

    若既有資料或新資料的 deadline_source 為 'manual'，則手動設定的 deadline 優先，
    不會被後續自動爬蟲覆蓋。
    """
    payload = {
        "title": row.get("title", "").strip(),
        "organizer": row.get("organizer"),
        "url": row.get("url"),
        "deadline": row.get("deadline"),
        "published_at": row.get("published_at"),
        "level": row.get("level") or "未分類",
        "level_reason": row.get("level_reason") or "",
        "category": row.get("category") or "一般競賽",
        "admission": row.get("admission") or "",
        "summary": row.get("summary") or "",
        "source": row.get("source") or "",
        "deadline_source": row.get("deadline_source"),
    }
    with conn() as c:
        existing = c.execute(
            "SELECT id FROM contests WHERE url = ?", (payload["url"],)
        ).fetchone()
        c.execute(
            """
            INSERT INTO contests(
                title, organizer, url, deadline, published_at,
                level, level_reason, category, admission, summary, source,
                deadline_source, created_at, updated_at
            )
            VALUES(
                :title, :organizer, :url, :deadline, :published_at,
                :level, :level_reason, :category, :admission, :summary, :source,
                :deadline_source, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT(url) DO UPDATE SET
                title = excluded.title,
                organizer = COALESCE(excluded.organizer, contests.organizer),
                deadline = CASE
                    WHEN excluded.deadline_source = 'manual' THEN excluded.deadline
                    WHEN contests.deadline_source = 'manual' THEN contests.deadline
                    ELSE COALESCE(excluded.deadline, contests.deadline)
                END,
                deadline_source = CASE
                    WHEN excluded.deadline_source = 'manual' THEN 'manual'
                    WHEN contests.deadline_source = 'manual' THEN 'manual'
                    ELSE COALESCE(excluded.deadline_source, contests.deadline_source)
                END,
                published_at = COALESCE(excluded.published_at, contests.published_at),
                level = excluded.level,
                level_reason = excluded.level_reason,
                category = excluded.category,
                admission = excluded.admission,
                summary = CASE
                    WHEN excluded.summary != '' THEN excluded.summary
                    ELSE contests.summary
                END,
                source = CASE
                    WHEN excluded.deadline_source = 'manual'
                         AND contests.source IS NOT NULL
                         AND contests.source != ''
                         AND contests.source != 'manual.csv'
                    THEN contests.source
                    ELSE excluded.source
                END,
                updated_at = CURRENT_TIMESTAMP
            """,
            payload,
        )
    return "updated" if existing else "inserted"


def get_by_id(contest_id: int):
    """依主鍵 id 取得單筆競賽資料，找不到回傳 None。"""
    with conn() as c:
        return c.execute("SELECT * FROM contests WHERE id = ?", (contest_id,)).fetchone()


def exists_url(url: str) -> bool:
    """檢查指定網址是否已存在於資料表中，供手動新增頁面避免重複建檔。"""
    with conn() as c:
        row = c.execute("SELECT 1 FROM contests WHERE url = ?", (url,)).fetchone()
        return row is not None
