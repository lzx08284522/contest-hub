"""靜態資料匯出與合併模組。

功能：
1. --restore       ：將 docs/data/contests.json 載入回 SQLite（供 GitHub Actions 乾淨環境保留歷史資料）。
2. --merge-catalog ：讀取 data/catalog.csv 並以 official_url 合併進 SQLite（不覆蓋已有截止日）。
3. --merge-manual  ：讀取 data/manual.csv 並以 url 合併進 SQLite（manual 的 deadline 優先且不被爬蟲覆蓋）。
4. 預設執行        ：依序合併 catalog.csv 與 manual.csv 後，匯出：
                     - docs/data/contests.json（完整靜態資料，含 version=1 與 status）
                     - docs/data/upcoming.json（精簡 5 筆近期截止，供 ESP32 使用）
                     - docs/data/contests.ics（iCalendar 行事曆訂閱檔）
"""

import argparse
import csv
import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import crawler
import db
from rules import (
    DISCLAIMER,
    admission_notes,
    admission_notes_by_level,
    classify_category,
    classify_levels_with_reason,
    classify_with_reason,
    compute_status,
    derive_level_from_levels,
    is_electronics_related,
    parse_levels_value,
)

BASE_DIR = Path(__file__).resolve().parent
DOCS_DATA_DIR = BASE_DIR / "docs" / "data"
CATALOG_CSV = BASE_DIR / "data" / "catalog.csv"
MANUAL_CSV = BASE_DIR / "data" / "manual.csv"
CONTESTS_JSON = DOCS_DATA_DIR / "contests.json"

TAIPEI_TZ = timezone(timedelta(hours=8))


def now_taipei_iso() -> str:
    """回傳台灣時間（UTC+8）ISO 8601 字串（精確到秒）。"""
    return datetime.now(TAIPEI_TZ).replace(microsecond=0).isoformat()


def restore_from_json(json_path: Path = CONTESTS_JSON) -> int:
    """將既有的 contests.json 載入回 contests.db，確保歷史資料與 deadline 不遺失。"""
    db.init()
    if not json_path.exists():
        return 0
    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[警告] 讀取 {json_path} 失敗，略過回填：{exc}")
        return 0

    items = data.get("items")
    if not isinstance(items, list):
        return 0

    with db.conn() as conn:
        fresh = not conn.execute("SELECT 1 FROM contests LIMIT 1").fetchone()
    ids = [item.get("id") for item in items if isinstance(item, dict)]
    retain_ids = (fresh and len(ids) == len(items)
                  and all(type(i) is int and 0 < i < 2**63-1 for i in ids)
                  and len(set(ids)) == len(ids))
    if retain_ids:
        items = sorted(items, key=lambda r: r["id"])
    count = 0
    for item in items:
        if not isinstance(item, dict) or not item.get("title") or not item.get("url"):
            continue
        db.upsert(
            {
                "title": item.get("title"),
                "organizer": item.get("organizer"),
                "url": item.get("url"),
                "deadline": item.get("deadline"),
                "published_at": item.get("published_at"),
                "level": item.get("level"),
                "levels": parse_levels_value(item.get("levels") or item.get("level")),
                "level_reason": item.get("level_reason"),
                "category": item.get("category"),
                "admission": item.get("admission"),
                "admission_junior": item.get("admission_junior"),
                "admission_senior": item.get("admission_senior"),
                "summary": item.get("summary"),
                "source": item.get("source") or "json_restore",
                "deadline_source": item.get("deadline_source"),
                "electronics_related": item.get("electronics_related"),
                "typical_month": item.get("typical_month"),
                "eligibility": item.get("eligibility"),
                "region_note": item.get("region_note"),
                "status": item.get("status"),
            }
        )
        count += 1
    if retain_ids:
        # Descending order leaves each higher ID free before moving lower rows.
        with db.conn() as conn:
            conn.executemany("UPDATE contests SET id=? WHERE url=?",
                             [(r["id"], r["url"]) for r in reversed(items) if r.get("url")])
    return count


def merge_catalog_csv(csv_path: Path = CATALOG_CSV) -> dict:
    """合併 data/catalog.csv 年度競賽目錄，以 official_url 為主鍵。

    目錄項目預設無當年度日期（status='待公告'）；若資料庫已有爬蟲或 manual.csv 的 deadline，
    不會被目錄覆蓋。
    """
    db.init()
    if not csv_path.exists():
        return {"inserted": 0, "updated": 0}

    inserted, updated = 0, 0
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            name = (r.get("name") or "").strip()
            official_url = (r.get("official_url") or "").strip()
            if not name or not official_url:
                continue

            organizer = (r.get("organizer") or "").strip() or None
            raw_levels = (r.get("levels") or "").strip()
            levels = parse_levels_value(raw_levels or r.get("level"))
            level = derive_level_from_levels(levels) if levels else ((r.get("level") or "").strip() or "未分類")
            category = (r.get("category") or "").strip() or "一般競賽"
            typical_month = (r.get("typical_month") or "").strip()
            eligibility = (r.get("eligibility") or "").strip()
            region_note = (r.get("region_note") or "").strip()
            admission_note = (r.get("admission_note") or "").strip()
            if not admission_note:
                admission_note = admission_notes(f"{name} {category}")
            elif DISCLAIMER not in admission_note:
                admission_note = f"{admission_note}（{DISCLAIMER}）"
            adm_by_level = admission_notes_by_level(f"{name} {category} {eligibility}", levels)

            electronics_related = (r.get("electronics_related") or "").strip()
            if electronics_related not in ("是", "否"):
                electronics_related = is_electronics_related(f"{name} {category} {eligibility}")

            status_note = (r.get("status_note") or "").strip()
            summary_parts = [p for p in [eligibility, f"通常時程：{typical_month}" if typical_month else "", status_note] if p]
            summary = "｜".join(summary_parts)[:300]

            row = {
                "title": name,
                "organizer": organizer,
                "url": official_url,
                "deadline": None,
                "published_at": None,
                "level": level,
                "levels": levels,
                "level_reason": f"來自年度競賽目錄（catalog.csv）手動分類為「{level}」",
                "category": category,
                "admission": admission_note,
                "admission_junior": adm_by_level["junior"],
                "admission_senior": adm_by_level["senior"],
                "summary": summary,
                "source": "catalog.csv",
                "deadline_source": "catalog",
                "electronics_related": electronics_related,
                "typical_month": typical_month,
                "eligibility": eligibility,
                "region_note": region_note,
                "status": "待公告",
            }
            status = db.upsert(row)
            if status == "inserted":
                inserted += 1
            else:
                updated += 1
    return {"inserted": inserted, "updated": updated}


def merge_manual_csv(csv_path: Path = MANUAL_CSV) -> dict:
    """合併 data/manual.csv 進資料庫，以 url 去重且標記 deadline_source='manual'。"""
    db.init()
    if not csv_path.exists():
        return {"inserted": 0, "updated": 0}

    inserted, updated = 0, 0
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            title = (r.get("title") or "").strip()
            url = (r.get("url") or "").strip()
            if not title or not url:
                continue

            organizer = (r.get("organizer") or "").strip() or None
            summary = (r.get("summary") or "").strip()
            deadline = crawler.parse_date(r.get("deadline"))
            published_at = crawler.parse_date(r.get("published_at"))

            text = f"{title} {summary} {organizer or ''}".strip()
            manual_levels_raw = (r.get("levels") or "").strip()
            manual_level = (r.get("level") or "").strip()
            manual_category = (r.get("category") or "").strip()
            if manual_levels_raw or manual_level:
                levels = parse_levels_value(manual_levels_raw or manual_level)
                level = manual_level or derive_level_from_levels(levels)
                level_reason = f"由 manual.csv 手動指定為「{level}」"
            else:
                levels, level_reason = classify_levels_with_reason(text)
                level = derive_level_from_levels(levels)

            category = manual_category or classify_category(text)
            electronics_related = (r.get("electronics_related") or "").strip()
            if electronics_related not in ("是", "否"):
                electronics_related = is_electronics_related(text)
            unknown = "升學採計未核實，請以當年度招生簡章為準。"

            row = {
                "title": title,
                "organizer": organizer,
                "url": url,
                "deadline": deadline,
                "published_at": published_at,
                "level": level,
                "levels": levels,
                "level_reason": level_reason,
                "category": category,
                "admission": unknown,
                "eligibility": (r.get("eligibility") or "").strip(),
                "admission_junior": unknown,
                "admission_senior": unknown,
                "summary": summary[:300],
                "source": "manual.csv",
                "deadline_source": "manual",
                "electronics_related": electronics_related,
                "region_note": (r.get("region_note") or "").strip(),
                "status": compute_status(deadline),
            }
            status = db.upsert(row)
            if status == "inserted":
                inserted += 1
            else:
                updated += 1
    return {"inserted": inserted, "updated": updated}


def _fetch_all_rows() -> list[dict]:
    """從 SQLite 讀取全部競賽資料並排序，確保每次輸出順序穩定。"""
    with db.conn() as c:
        rows = c.execute(
            """
            SELECT id, title, organizer, url, deadline, published_at,
                   level, levels, level_reason, category, admission,
                   admission_junior, admission_senior, summary,
                   source, deadline_source, electronics_related,
                   typical_month, eligibility, region_note
            FROM contests
            ORDER BY deadline IS NULL, deadline ASC, published_at DESC, id ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def build_contests_payload(
    rows: list[dict],
    generated_at: str | None = None,
    today: date | None = None,
) -> dict:
    """組合完整版 contests.json 結構（維持 version=1 相容性，並計算每筆 status）。"""
    today = today or datetime.now(TAIPEI_TZ).date()
    fields = [
        "id",
        "title",
        "organizer",
        "url",
        "deadline",
        "published_at",
        "level",
        "levels",
        "level_reason",
        "category",
        "admission",
        "admission_junior",
        "admission_senior",
        "summary",
        "source",
        "deadline_source",
        "electronics_related",
        "typical_month",
        "eligibility",
        "region_note",
    ]
    items = []
    for row in rows:
        item = {k: row.get(k) for k in fields}
        item["levels"] = parse_levels_value(item.get("levels") or item.get("level"))
        item["electronics_related"] = item.get("electronics_related") or is_electronics_related(
            f"{item.get('title', '')} {item.get('summary', '')} {item.get('category', '')}"
        )
        item["status"] = compute_status(item.get("deadline"), today=today)
        items.append(item)

    return {
        "version": 1,
        "generated_at": generated_at or now_taipei_iso(),
        "items": items,
    }


def _upcoming_rows(rows: list[dict], today: date | None = None) -> list[dict]:
    """篩選出有合法 deadline 且尚未截止（>= today）的資料並依截止日排序。"""
    today = today or datetime.now(TAIPEI_TZ).date()
    today_str = today.isoformat()
    valid = []
    for row in rows:
        dl = row.get("deadline")
        if not dl:
            continue
        try:
            date.fromisoformat(dl)
        except ValueError:
            continue
        if dl >= today_str:
            valid.append(row)
    valid.sort(key=lambda r: (r["deadline"], r.get("id") or 0))
    return valid


def build_upcoming_payload(
    rows: list[dict],
    today: date | None = None,
    limit: int = 5,
) -> dict:
    """組合精簡版 upcoming.json（含 title、deadline、level、levels），供 ESP32 讀取。"""
    upcoming = _upcoming_rows(rows, today=today)[:limit]
    return {
        "version": 1,
        "items": [
            {
                "title": r["title"],
                "deadline": r["deadline"],
                "level": r.get("level") or "未分類",
                "levels": parse_levels_value(r.get("levels") or r.get("level")),
            }
            for r in upcoming
        ],
    }


def _escape_ical(text: str | None) -> str:
    """依 RFC 5545 規範跳脫 iCalendar 文字中的特殊字元。"""
    s = (text or "").replace("\\", "\\\\")
    s = s.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")
    s = s.replace(",", "\\,").replace(";", "\\;")
    return s


def _fold_ical_line(line: str, limit: int = 75) -> list[str]:
    """依 RFC 5545 將超過 75 bytes 的長行折行，接續行前方加一個空白。"""
    encoded = line.encode("utf-8")
    if len(encoded) <= limit:
        return [line]

    chunks = []
    current = ""
    current_bytes = 0

    for ch in line:
        ch_bytes = len(ch.encode("utf-8"))
        if current_bytes + ch_bytes > limit:
            chunks.append(current)
            current = " " + ch
            current_bytes = 1 + ch_bytes
        else:
            current += ch
            current_bytes += ch_bytes
    if current:
        chunks.append(current)
    return chunks


def make_ics_uid(url: str) -> str:
    """以網址雜湊產生固定不重複的 iCalendar UID。"""
    digest = hashlib.sha256((url or "").encode("utf-8")).hexdigest()[:16]
    return f"contest-{digest}@contest-hub"


def build_ics(
    rows: list[dict],
    today: date | None = None,
    dtstamp: str | None = None,
    calname: str = "全國升學競賽截止日（全部）",
) -> str:
    """產生只含未截止且有 deadline 項目的全天事件 .ics 內容（含前 7 天與前 1 天提醒）。"""
    upcoming = _upcoming_rows(rows, today=today)
    stamp = dtstamp or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    raw_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//ContestHub//Taiwan Student Contest Hub//ZH",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_escape_ical(calname)}",
        "X-WR-TIMEZONE:Asia/Taipei",
    ]

    for r in upcoming:
        dl_date = date.fromisoformat(r["deadline"])
        dtstart = dl_date.strftime("%Y%m%d")
        # iCalendar 全天事件的 DTEND 為結束隔日（不包含當天）
        dtend = (dl_date + timedelta(days=1)).strftime("%Y%m%d")
        uid = make_ics_uid(r["url"])
        desc_parts = [
            f"主辦單位：{r.get('organizer') or '未標註'}",
            f"適用學制：{r.get('level') or '未分類'}（{r.get('category') or '一般競賽'}）",
            f"升學關聯：{r.get('admission') or '僅供參考，請以當年度簡章為準'}",
            f"原始連結：{r['url']}",
        ]
        description = "\n".join(desc_parts)

        raw_lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{dtstart}",
                f"DTEND;VALUE=DATE:{dtend}",
                f"SUMMARY:{_escape_ical('[截止] ' + r['title'])}",
                f"DESCRIPTION:{_escape_ical(description)}",
                f"URL:{_escape_ical(r['url'])}",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                f"DESCRIPTION:{_escape_ical(r['title'] + ' 將於 7 天後截止')}",
                "TRIGGER:-P7D",
                "END:VALARM",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                f"DESCRIPTION:{_escape_ical(r['title'] + ' 將於明天截止')}",
                "TRIGGER:-P1D",
                "END:VALARM",
                "END:VEVENT",
            ]
        )

    raw_lines.append("END:VCALENDAR")

    folded_lines: list[str] = []
    for line in raw_lines:
        folded_lines.extend(_fold_ical_line(line))
    return "\r\n".join(folded_lines) + "\r\n"


def _existing_json_has_items(json_path: Path) -> bool:
    """檢查既有 contests.json 是否已含有資料，避免所有爬蟲失敗時被空資料覆蓋。"""
    if not json_path.exists():
        return False
    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
        return bool(data.get("items"))
    except (OSError, json.JSONDecodeError):
        return False


def export_all(
    output_dir: Path = DOCS_DATA_DIR,
    manual_csv: Path = MANUAL_CSV,
    catalog_csv: Path | None = CATALOG_CSV,
    today: date | None = None,
    allow_empty: bool = False,
) -> dict:
    """合併 catalog.csv 與 manual.csv 後，匯出 contests.json、upcoming.json 與 contests.ics。"""
    db.init()
    if catalog_csv and catalog_csv.exists():
        merge_catalog_csv(catalog_csv)
    if manual_csv and manual_csv.exists():
        merge_manual_csv(manual_csv)

    rows = _fetch_all_rows()
    contests_path = output_dir / "contests.json"
    upcoming_path = output_dir / "upcoming.json"
    ics_path = output_dir / "contests.ics"

    if not rows and not allow_empty and _existing_json_has_items(contests_path):
        print("[警告] 資料庫目前沒有競賽資料，保留既有 docs/data/contests.json 不覆蓋。")
        return {"skipped": True, "total": 0, "upcoming": 0, "status_counts": {}}

    output_dir.mkdir(parents=True, exist_ok=True)
    today = today or datetime.now(TAIPEI_TZ).date()

    contests_payload = build_contests_payload(rows, today=today)
    upcoming_payload = build_upcoming_payload(rows, today=today, limit=5)

    # 依學制與電子科專區產生 5 份 .ics（共用的競賽維持相同 UID）
    ics_specs = [
        ("contests.ics", "全國升學競賽截止日（全部）", rows),
        (
            "contests-junior.ics",
            "全國升學競賽截止日（國中）",
            [r for r in rows if "國中" in parse_levels_value(r.get("levels") or r.get("level"))],
        ),
        (
            "contests-senior.ics",
            "全國升學競賽截止日（高中）",
            [r for r in rows if "高中" in parse_levels_value(r.get("levels") or r.get("level"))],
        ),
        (
            "contests-vocational.ics",
            "全國升學競賽截止日（高職）",
            [r for r in rows if "高職" in parse_levels_value(r.get("levels") or r.get("level"))],
        ),
        (
            "contests-electronics.ics",
            "全國升學競賽截止日（電子科相關）",
            [r for r in rows if (r.get("electronics_related") or "") == "是"],
        ),
    ]

    contests_path.write_text(
        json.dumps(contests_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    upcoming_path.write_text(
        json.dumps(upcoming_payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    for filename, calname, filtered_rows in ics_specs:
        (output_dir / filename).write_text(
            build_ics(filtered_rows, today=today, calname=calname),
            encoding="utf-8",
            newline="",
        )

    status_counts = {}
    for it in contests_payload["items"]:
        st = it["status"]
        status_counts[st] = status_counts.get(st, 0) + 1

    return {
        "skipped": False,
        "total": len(contests_payload["items"]),
        "upcoming": len(upcoming_payload["items"]),
        "status_counts": status_counts,
    }


def main():
    parser = argparse.ArgumentParser(description="全國高中職升學競賽靜態資料匯出工具")
    parser.add_argument(
        "--restore",
        action="store_true",
        help="將既有的 docs/data/contests.json 載入回 contests.db",
    )
    parser.add_argument(
        "--merge-catalog",
        action="store_true",
        help="僅合併 data/catalog.csv 進 contests.db",
    )
    parser.add_argument(
        "--merge-manual",
        action="store_true",
        help="僅合併 data/manual.csv 進 contests.db",
    )
    parser.add_argument("--skip-catalog", action="store_true", help="略過無當期截止日的年度目錄匯入")
    args = parser.parse_args()

    if args.restore:
        restored = restore_from_json()
        print(f"已從 docs/data/contests.json 回填 {restored} 筆資料到資料庫")
        return

    if args.merge_catalog:
        stats = merge_catalog_csv()
        print(f"catalog.csv 合併完成 → 新增 {stats['inserted']} 筆、更新 {stats['updated']} 筆")
        return

    if args.merge_manual:
        stats = merge_manual_csv()
        print(f"manual.csv 合併完成 → 新增 {stats['inserted']} 筆、更新 {stats['updated']} 筆")
        return

    res = export_all(catalog_csv=None if args.skip_catalog else CATALOG_CSV)
    if not res["skipped"]:
        print(
            f"匯出完成 → 共 {res['total']} 筆（狀態分布：{res['status_counts']}；"
            f"即將截止 {res['upcoming']} 筆寫入 upcoming.json 與 contests.ics）"
        )


if __name__ == "__main__":
    main()
