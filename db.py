"""SQLite 資料庫管理模組：負責資料表初始化、欄位自動遷移與競賽資料寫入/查詢。"""

import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("contests.db")

# 預留給後續擴充與欄位自動檢查的新增欄位
EXTRA_COLUMNS = {
    "published_at": "TEXT",         # 官方公告日期 YYYY-MM-DD（區分公告日與截止日）
    "levels": "TEXT",               # 適用學制陣列 JSON（如 ["國中", "高中", "高職"]）
    "level_reason": "TEXT",         # 高中/高職/國中分類判斷依據（方便除錯與檢查）
    "category": "TEXT",             # 競賽類別標籤
    "deadline_source": "TEXT",      # 截止日來源：auto（爬蟲） / manual（手動） / catalog（目錄）
    "electronics_related": "TEXT",  # 是否與電子科／電機與電子群／物聯網／嵌入式／程式相關：是 / 否
    "typical_month": "TEXT",        # 通常舉辦或報名月份（由 catalog.csv 提供）
    "eligibility": "TEXT",          # 參賽對象說明
    "region_note": "TEXT",          # 區域備註（供使用者自訂所在就學區，如免試入學區域）
    "admission_junior": "TEXT",     # 國中升學關聯說明（免試入學超額比序／特色招生等）
    "admission_senior": "TEXT",     # 高中／高職升學關聯說明
    "status": "TEXT",               # 狀態：報名中 / 已截止 / 待公告
    "year": "INTEGER",              # 競賽年度（西元）
    "registration_start": "TEXT",   # 報名開始日期 YYYY-MM-DD
    "submission_deadline": "TEXT",  # 作品繳交截止日期 YYYY-MM-DD
    "preliminary_date": "TEXT",     # 初賽日期 YYYY-MM-DD
    "semifinal_date": "TEXT",       # 複賽日期 YYYY-MM-DD
    "final_date": "TEXT",           # 決賽日期 YYYY-MM-DD
    "location": "TEXT",             # 比賽地點
    "fee": "TEXT",                  # 報名費用
    "team_type": "TEXT",            # 個人或團體
    "related_departments": "TEXT",  # 相關高職科別 JSON 陣列
    "related_university_majors": "TEXT",  # 相關大學科系 JSON 陣列
    "admission_tier": "TEXT",       # 升學價值分級：A / B / C / D
    "admission_basis": "TEXT",      # 升學採計依據（A 類必填年度、管道與官方規定）
    "registration_url": "TEXT",     # 報名網址
    "evidence": "TEXT",             # 原始資料證據摘錄
    "last_verified_at": "TEXT",     # 最後確認時間 ISO 8601
    "verification_status": "TEXT",  # 驗證狀態：verified / unverified / mock_unverified
    "created_at": "TEXT",           # 建立時間
    "updated_at": "TEXT",           # 更新時間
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
                deadline TEXT,              -- 截止日期 YYYY-MM-DD（抓不到或未公布存 NULL）
                published_at TEXT,          -- 官方公告日期 YYYY-MM-DD
                level TEXT,                 -- 國中 / 高中 / 高職 / 高中高職皆可 / 跨學制 / 未分類
                levels TEXT,                -- 適用學制 JSON 陣列
                level_reason TEXT,          -- 判斷依據（記錄命中的關鍵字，方便除錯）
                category TEXT,              -- 類別標籤
                admission TEXT,             -- 升學關聯說明（僅供參考，請以當年度簡章為準）
                admission_junior TEXT,      -- 國中升學關聯說明
                admission_senior TEXT,      -- 高中／高職升學關聯說明
                summary TEXT,
                source TEXT,
                deadline_source TEXT,       -- 截止日來源：auto / manual / catalog
                electronics_related TEXT,   -- 是 / 否
                typical_month TEXT,         -- 通常舉辦或報名月份
                eligibility TEXT,           -- 參賽對象
                region_note TEXT,           -- 區域備註
                status TEXT,                -- 報名中 / 已截止 / 待公告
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

    合併優先權：
    1. manual.csv / 手動資料的 deadline 永遠優先，不會被爬蟲或目錄覆蓋。
    2. catalog.csv 只補齊空白日期與目錄欄位（electronics_related、typical_month、eligibility），
       不會覆蓋爬蟲或人工已取得的當年度 deadline 與公告日。
    """
    raw_levels = row.get("levels")
    if isinstance(raw_levels, list):
        levels_json = json.dumps(raw_levels, ensure_ascii=False)
    elif isinstance(raw_levels, str):
        levels_json = raw_levels
    else:
        levels_json = "[]"

    payload = {
        "title": row.get("title", "").strip(),
        "organizer": row.get("organizer"),
        "url": row.get("url"),
        "deadline": row.get("deadline"),
        "published_at": row.get("published_at"),
        "level": row.get("level") or "未分類",
        "levels": levels_json,
        "level_reason": row.get("level_reason") or "",
        "category": row.get("category") or "一般競賽",
        "admission": row.get("admission") or "",
        "admission_junior": row.get("admission_junior") or "",
        "admission_senior": row.get("admission_senior") or "",
        "summary": row.get("summary") or "",
        "source": row.get("source") or "",
        "deadline_source": row.get("deadline_source"),
        "electronics_related": row.get("electronics_related") or "否",
        "typical_month": row.get("typical_month") or "",
        "eligibility": row.get("eligibility") or "",
        "region_note": row.get("region_note") or "",
        "status": row.get("status") or "",
    }
    with conn() as c:
        existing = c.execute(
            "SELECT id FROM contests WHERE url = ?", (payload["url"],)
        ).fetchone()
        c.execute(
            """
            INSERT INTO contests(
                title, organizer, url, deadline, published_at,
                level, levels, level_reason, category, admission,
                admission_junior, admission_senior, summary, source,
                deadline_source, electronics_related, typical_month, eligibility,
                region_note, status, created_at, updated_at
            )
            VALUES(
                :title, :organizer, :url, :deadline, :published_at,
                :level, :levels, :level_reason, :category, :admission,
                :admission_junior, :admission_senior, :summary, :source,
                :deadline_source, :electronics_related, :typical_month, :eligibility,
                :region_note, :status, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT(url) DO UPDATE SET
                title = CASE
                    WHEN excluded.deadline_source = 'catalog'
                         AND contests.source NOT IN ('', 'catalog.csv')
                    THEN contests.title
                    ELSE excluded.title
                END,
                organizer = COALESCE(excluded.organizer, contests.organizer),
                deadline = CASE
                    WHEN excluded.deadline_source = 'manual' THEN excluded.deadline
                    WHEN contests.deadline_source = 'manual' THEN contests.deadline
                    WHEN excluded.deadline_source = 'catalog' THEN COALESCE(contests.deadline, excluded.deadline)
                    ELSE COALESCE(excluded.deadline, contests.deadline)
                END,
                deadline_source = CASE
                    WHEN excluded.deadline_source = 'manual' THEN 'manual'
                    WHEN contests.deadline_source = 'manual' THEN 'manual'
                    WHEN excluded.deadline_source = 'catalog' THEN COALESCE(contests.deadline_source, excluded.deadline_source)
                    ELSE COALESCE(excluded.deadline_source, contests.deadline_source)
                END,
                published_at = COALESCE(excluded.published_at, contests.published_at),
                level = CASE
                    WHEN excluded.deadline_source = 'manual' THEN excluded.level
                    WHEN contests.deadline_source = 'manual' THEN contests.level
                    WHEN excluded.deadline_source = 'catalog' AND excluded.level != '未分類' THEN excluded.level
                    ELSE excluded.level
                END,
                levels = CASE
                    WHEN excluded.deadline_source = 'manual' THEN excluded.levels
                    WHEN contests.deadline_source = 'manual' THEN contests.levels
                    WHEN excluded.deadline_source = 'catalog' AND excluded.levels != '[]' THEN excluded.levels
                    WHEN excluded.levels != '[]' THEN excluded.levels
                    ELSE contests.levels
                END,
                level_reason = CASE
                    WHEN excluded.deadline_source = 'manual' THEN excluded.level_reason
                    WHEN contests.deadline_source = 'manual' THEN contests.level_reason
                    WHEN excluded.deadline_source = 'catalog' AND excluded.level_reason != '' THEN excluded.level_reason
                    ELSE excluded.level_reason
                END,
                category = CASE
                    WHEN excluded.deadline_source = 'manual' THEN excluded.category
                    WHEN contests.deadline_source = 'manual' THEN contests.category
                    WHEN excluded.deadline_source = 'catalog' AND excluded.category != '' THEN excluded.category
                    ELSE excluded.category
                END,
                admission = CASE
                    WHEN excluded.admission != '' THEN excluded.admission
                    ELSE contests.admission
                END,
                admission_junior = CASE
                    WHEN excluded.admission_junior != '' THEN excluded.admission_junior
                    ELSE contests.admission_junior
                END,
                admission_senior = CASE
                    WHEN excluded.admission_senior != '' THEN excluded.admission_senior
                    ELSE contests.admission_senior
                END,
                summary = CASE
                    WHEN excluded.deadline_source = 'catalog' AND contests.summary != '' THEN contests.summary
                    WHEN excluded.summary != '' THEN excluded.summary
                    ELSE contests.summary
                END,
                source = CASE
                    WHEN excluded.deadline_source IN ('manual', 'catalog')
                         AND contests.source IS NOT NULL
                         AND contests.source != ''
                         AND contests.source NOT IN ('manual.csv', 'catalog.csv')
                    THEN contests.source
                    ELSE excluded.source
                END,
                electronics_related = CASE
                    WHEN excluded.electronics_related = '是' OR contests.electronics_related = '是' THEN '是'
                    ELSE '否'
                END,
                typical_month = CASE
                    WHEN excluded.typical_month != '' THEN excluded.typical_month
                    ELSE contests.typical_month
                END,
                eligibility = CASE
                    WHEN excluded.eligibility != '' THEN excluded.eligibility
                    ELSE contests.eligibility
                END,
                region_note = CASE
                    WHEN excluded.region_note != '' THEN excluded.region_note
                    ELSE contests.region_note
                END,
                status = CASE
                    WHEN excluded.status != '' THEN excluded.status
                    ELSE contests.status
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
