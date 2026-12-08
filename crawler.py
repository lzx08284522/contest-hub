"""競賽爬蟲模組。

用法：
    python crawler.py            # 依 SOURCES 設定爬取所有允許的官方來源
    python crawler.py sample.csv # 從 CSV 匯入（手動補資料／備案）
"""

import csv
import re
import sys
import time
from datetime import date
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

import db
from rules import admission_notes, classify_category, classify_with_reason

HEADERS = {"User-Agent": "ContestHub-School-Project/0.1 (student project)"}
DELAY = 2  # 禮貌爬取間隔（至少 2 秒）
TIMEOUT = 15  # 單次 HTTP 請求逾時秒數

# ---- 資料來源設定（可依 README 教學新增） ----
SOURCES = [
    {
        "name": "勞動部技能檢定中心－競賽最新消息",
        "url": "https://www.wdasec.gov.tw/News.aspx?n=BD34663BD4EC9F4C&sms=535E01AC52EFB5A7",
        "item": "div.in table tr",
        "title": "td a",
        "title_attr": "title",          # 此站連結文字會被截斷，title 屬性有完整標題
        "strip_prefix": "移至 ",         # 無障礙提示前綴
        "link": "td a",
        "date": "td[data-title='發布日期']",
        "date_type": "published",       # 此欄位為公告發布日，非報名截止日
        "organizer": "勞動部勞動力發展署技能檢定中心",
    },
    {
        "name": "國立臺灣科學教育館－科展資訊管理系統",
        "url": "https://twsf.ntsec.gov.tw/News.aspx?lang=1",
        "item": "div.NewsBox ul li.NewsBar",
        "title": "a",
        "title_attr": "title",
        "link": "a",
        "date": "h1",
        "date_type": "published",
        "organizer": "國立臺灣科學教育館",
    },
    {
        "name": "APCS 大學程式設計先修檢測－檢測公告",
        "url": "https://apcs.csie.ntnu.edu.tw/index.php/news/",
        "item": "div.row.d-flex.text-dark",
        "title": "a",
        "link": "a",
        "date": "div.col-md-3",
        "date_type": "published",
        "organizer": "國立臺灣師範大學（APCS 執行單位）",
        "include_keywords": ["檢測", "報名", "APCS", "試場", "複查"],
        "exclude_keywords": ["暫停服務"],
    },
]


def check_robots(url: str) -> tuple[bool, str, float]:
    """檢查目標網址的 robots.txt，回傳 (是否允許, 說明文字, 建議間隔秒數)。"""
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    robots_url = f"{base}/robots.txt"
    try:
        resp = requests.get(robots_url, headers=HEADERS, timeout=10)
    except requests.exceptions.RequestException as exc:
        return False, f"讀取 robots.txt 失敗（{exc}），保守略過", DELAY

    if resp.status_code == 404:
        return True, "無 robots.txt（HTTP 404）", DELAY

    if resp.status_code >= 400:
        return False, f"robots.txt 回應 HTTP {resp.status_code}，保守略過", DELAY

    rp = RobotFileParser()
    rp.parse(resp.text.splitlines())
    if not rp.can_fetch(HEADERS["User-Agent"], url):
        return False, f"robots.txt 不允許爬取：{url}", DELAY

    crawl_delay = rp.crawl_delay(HEADERS["User-Agent"])
    effective_delay = max(DELAY, float(crawl_delay)) if crawl_delay else DELAY
    if effective_delay > 30:
        return False, f"robots.txt 要求 Crawl-delay={effective_delay:.0f} 秒過長，已略過", effective_delay
    return True, "robots.txt 允許爬取", effective_delay


def allowed(url: str) -> bool:
    """簡化版 robots.txt 檢查介面，僅回傳是否允許爬取。"""
    ok, _, _ = check_robots(url)
    return ok


def parse_date(text: str | None) -> str | None:
    """解析西元年與民國年日期為 YYYY-MM-DD；抓不到或日期不合法回傳 None（存為 NULL）。

    支援範例：
    - 西元：2026-12-31、2026/12/31、2026.11.09、2026年1月5日
    - 民國：115/12/31、115-12-03、115.01.05、115年3月9日、民國115年3月9日
    """
    m = re.search(
        r"(?:民國\s*)?(\d{2,4})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})",
        text or "",
    )
    if not m:
        return None
    y, mo, d = map(int, m.groups())
    if y <= 0:
        return None
    if y < 1911:
        y += 1911
    if y > 2100:
        return None
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return None


def extract_deadline_from_text(text: str | None) -> str | None:
    """若標題明確寫出『YYYY年MM月DD日止/截止』或民國年截止日，嘗試解析為截止日。"""
    m = re.search(
        r"((?:民國\s*)?\d{2,4}\s*[-/.年]\s*\d{1,2}\s*[-/.月]\s*\d{1,2})\s*日?\s*(?:止|截止)",
        text or "",
    )
    if not m:
        return None
    return parse_date(m.group(1))


def _extract_title(tag, src: dict) -> str:
    """從標題元素抽取完整文字，必要時讀取屬性並移除無障礙前綴。"""
    attr_name = src.get("title_attr")
    text = ""
    if attr_name and tag.get(attr_name):
        text = str(tag.get(attr_name)).strip()
    if not text:
        text = tag.get_text(" ", strip=True)
    prefix = src.get("strip_prefix")
    if prefix and text.startswith(prefix):
        text = text[len(prefix):].strip()
    return text


def make_row(
    title: str,
    url: str,
    deadline: str | None,
    organizer: str | None,
    summary: str | None,
    source: str,
    published_at: str | None = None,
    deadline_source: str | None = None,
    level: str | None = None,
    level_reason: str | None = None,
    category: str | None = None,
) -> dict:
    """整理成準備寫入資料庫的競賽字典，並自動計算學制分類、判斷依據與升學關聯。"""
    clean_title = (title or "").strip()
    clean_summary = (summary or "").strip()[:300]
    clean_org = (organizer or "").strip()
    text = f"{clean_title} {clean_summary} {clean_org}".strip()
    auto_level, auto_reason = classify_with_reason(text)

    if deadline_source is None and deadline:
        deadline_source = "auto"

    return {
        "title": clean_title,
        "organizer": clean_org or None,
        "url": url.strip(),
        "deadline": deadline,
        "published_at": published_at,
        "level": level or auto_level,
        "level_reason": level_reason if level_reason is not None else auto_reason,
        "category": category or classify_category(text),
        "admission": admission_notes(text),
        "summary": clean_summary,
        "source": source,
        "deadline_source": deadline_source,
    }


def crawl(src: dict) -> dict:
    """爬取單一來源並寫入資料庫，回傳執行結果統計。單一來源失敗不會拋出例外中斷程式。"""
    result = {
        "name": src.get("name", src.get("url", "未命名來源")),
        "inserted": 0,
        "updated": 0,
        "skipped": 0,
        "error": None,
    }

    ok, msg, wait_sec = check_robots(src["url"])
    if not ok:
        result["error"] = msg
        return result

    # 同一主機檢查完 robots.txt 後先禮貌等待再抓取頁面
    time.sleep(max(DELAY, wait_sec))

    try:
        resp = requests.get(src["url"], headers=HEADERS, timeout=TIMEOUT)
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        result["error"] = f"連線逾時（超過 {TIMEOUT} 秒）"
        return result
    except requests.exceptions.HTTPError as exc:
        code = exc.response.status_code if exc.response is not None else "未知"
        hint = "（網站可能擋掉雲端主機或 GitHub Actions IP）" if code in (403, 429) else ""
        result["error"] = f"HTTP {code} 錯誤{hint}：{exc}"
        return result
    except requests.exceptions.RequestException as exc:
        result["error"] = f"HTTP 請求失敗：{exc}"
        return result

    resp.encoding = resp.apparent_encoding or resp.encoding or "utf-8"
    soup = BeautifulSoup(resp.text, "html.parser")

    items = soup.select(src["item"])
    if not items:
        result["error"] = f"找不到符合 selector `{src['item']}` 的項目（網頁可能已改版）"
        return result

    for it in items:
        t = it.select_one(src["title"])
        a = it.select_one(src["link"])
        if not t or not a or not a.get("href"):
            continue
        href = a["href"].strip()
        if not href or href.startswith("#") or href.lower().startswith("javascript:"):
            continue

        title = _extract_title(t, src)
        if not title:
            continue

        item_text = it.get_text(" ", strip=True)
        check_text = f"{title} {item_text}"

        if src.get("exclude_keywords") and any(k in check_text for k in src["exclude_keywords"]):
            result["skipped"] += 1
            continue
        if src.get("include_keywords") and not any(k in check_text for k in src["include_keywords"]):
            result["skipped"] += 1
            continue

        d = it.select_one(src["date"]) if src.get("date") else None
        parsed_date = parse_date(d.get_text(" ", strip=True)) if d else None

        if src.get("date_type") == "published":
            published_at = parsed_date
            deadline = extract_deadline_from_text(title)
        else:
            published_at = None
            deadline = parsed_date

        row = make_row(
            title=title,
            url=urljoin(src["url"], href),
            deadline=deadline,
            organizer=src.get("organizer"),
            summary=item_text,
            source=src["name"],
            published_at=published_at,
        )
        status = db.upsert(row)
        if status == "inserted":
            result["inserted"] += 1
        else:
            result["updated"] += 1

    return result


def crawl_all(sources: list[dict] | None = None) -> list[dict]:
    """依序執行所有來源爬蟲，確保單一來源失敗不影響其他來源。"""
    target_sources = SOURCES if sources is None else sources
    results = []
    for idx, src in enumerate(target_sources):
        try:
            res = crawl(src)
        except Exception as exc:
            res = {
                "name": src.get("name", "未命名來源"),
                "inserted": 0,
                "updated": 0,
                "skipped": 0,
                "error": f"未預期錯誤：{exc}",
            }
        results.append(res)
        if res["error"]:
            print(f"[失敗] {res['name']} → {res['error']}")
        else:
            print(
                f"[成功] {res['name']} → 新增 {res['inserted']} 筆、更新 {res['updated']} 筆"
                + (f"（略過 {res['skipped']} 筆非競賽公告）" if res["skipped"] else "")
            )
        if idx < len(target_sources) - 1:
            time.sleep(DELAY)
    return results


def import_csv(path: str) -> dict:
    """從 CSV 匯入競賽資料（手動補資料／爬蟲備案），回傳新增與更新筆數。"""
    inserted, updated = 0, 0
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if not r.get("title") or not r.get("url"):
                continue
            status = db.upsert(
                make_row(
                    title=r["title"],
                    url=r["url"],
                    deadline=parse_date(r.get("deadline")),
                    organizer=r.get("organizer"),
                    summary=r.get("summary"),
                    source=r.get("source") or "手動/CSV",
                    published_at=parse_date(r.get("published_at")),
                )
            )
            if status == "inserted":
                inserted += 1
            else:
                updated += 1
    return {"inserted": inserted, "updated": updated}


if __name__ == "__main__":
    db.init()
    if len(sys.argv) > 1:
        stats = import_csv(sys.argv[1])
        print(f"CSV 匯入完成 → 新增 {stats['inserted']} 筆、更新 {stats['updated']} 筆")
    else:
        results = crawl_all()
        total_ins = sum(r["inserted"] for r in results)
        total_upd = sum(r["updated"] for r in results)
        failed = sum(1 for r in results if r["error"])
        print(f"全部完成：共新增 {total_ins} 筆、更新 {total_upd} 筆、失敗來源 {failed} 個")
