"""競賽爬蟲模組（支援分頁、robots.txt 與 Crawl-delay 遵守、相關性過濾、同競賽合併與內頁截止日擷取）。

用法：
    python crawler.py            # 依 SOURCES 設定爬取所有允許的官方來源
    python crawler.py sample.csv # 從 CSV 匯入（手動補資料／備案）
"""

import csv
import json
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

import db
from rules import (
    admission_notes,
    admission_notes_by_level,
    are_similar_contests,
    classify_category,
    classify_levels_with_reason,
    classify_with_reason,
    compute_status,
    derive_level_from_levels,
    is_electronics_related,
    is_relevant_announcement,
    parse_levels_value,
)

HEADERS = {"User-Agent": "ContestHub-School-Project/0.1 (student project)"}
DELAY = 2        # 預設禮貌爬取間隔（至少 2 秒）
TIMEOUT = 15     # 單次 HTTP 請求逾時秒數
MAX_PAGES_CAP = 5

# ---- 資料來源設定（可依 README 教學新增） ----
SOURCES = [
    {
        "name": "勞動部技能檢定中心－競賽最新消息",
        "url": "https://www.wdasec.gov.tw/News.aspx?n=BD34663BD4EC9F4C&sms=535E01AC52EFB5A7",
        "page_url_template": "https://www.wdasec.gov.tw/News.aspx?n=BD34663BD4EC9F4C&sms=535E01AC52EFB5A7&page={page}&PageSize=20",
        "max_pages": 2,
        "item": "div.in table tr",
        "title": "td a",
        "title_attr": "title",
        "strip_prefix": "移至 ",
        "link": "td a",
        "date": "td[data-title='發布日期']",
        "date_type": "published",
        "organizer": "勞動部勞動力發展署技能檢定中心",
    },
    {
        "name": "全國高級中等學校技藝競賽－工業類",
        "url": "https://sci-me.k12ea.gov.tw/Contest/ContestAnnounList?c_class=1",
        "page_url_template": "https://sci-me.k12ea.gov.tw/Contest/ContestAnnounList?c_class=1&page={page}",
        "max_pages": 2,
        "item": "table tr",
        "title": "a[href*='ContestView']",
        "title_attr": "title",
        "link": "a[href*='ContestView']",
        "date": "td:first-child",
        "date_type": "published",
        "organizer": "教育部國民及學前教育署",
    },
    {
        "name": "全國高級中等學校技藝競賽－商業類",
        "url": "https://sci-me.k12ea.gov.tw/Contest/ContestAnnounList?c_class=2",
        "max_pages": 1,
        "item": "table tr",
        "title": "a[href*='ContestView']",
        "title_attr": "title",
        "link": "a[href*='ContestView']",
        "date": "td:first-child",
        "date_type": "published",
        "organizer": "教育部國民及學前教育署",
    },
    {
        "name": "國立臺灣科學教育館－科展資訊管理系統",
        "url": "https://twsf.ntsec.gov.tw/News.aspx?lang=1",
        "page_url_template": "https://twsf.ntsec.gov.tw/News.aspx?lang=1&p={page}",
        "max_pages": 2,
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
        "page_url_template": "https://apcs.csie.ntnu.edu.tw/index.php/news/page/{page}/",
        "max_pages": 2,
        "item": "div.row.d-flex.text-dark",
        "title": "a",
        "link": "a",
        "date": "div.col-md-3",
        "date_type": "published",
        "organizer": "國立臺灣師範大學（APCS 執行單位）",
        "detail_selector": "div.entry-content, article, main",
    },
    {
        "name": "智慧鐵人創意競賽－最新消息",
        "url": "https://ironman.creativity.edu.tw/",
        "max_pages": 1,
        "item": "div.list_item",
        "title": "p.title",
        "link": "a.item",
        "date": "small.date",
        "date_type": "published",
        "organizer": "教育部青年發展署／智慧鐵人創意競賽",
    },
    {
        "name": "資安技能金盾獎－最新消息",
        "url": "https://csc.nics.nat.gov.tw/news.aspx",
        "max_pages": 1,
        "item": "div.News_T",
        "title": "a",
        "link": "a",
        "date": "font",
        "date_type": "published",
        "organizer": "國家資通安全研究院",
    },
    {
        "name": "全國學生音樂比賽－最新消息",
        "url": "https://web.arte.gov.tw/music/News_M/NewsList.asp",
        "max_pages": 1,
        "item": "div.detail_listNewsBox ul li",
        "title": "a",
        "title_attr": "title",
        "link": "a",
        "date": "span.detail_newsDate",
        "date_type": "published",
        "organizer": "國立臺灣藝術教育館（全國學生音樂比賽）",
    },
    {
        "name": "全國學生美術比賽－最新消息",
        "url": "https://web.arte.gov.tw/NSAC/index_news.aspx",
        "max_pages": 1,
        "item": "ul li",
        "title": "a[href*='news_show.aspx']",
        "link": "a[href*='news_show.aspx']",
        "date_from_item": True,
        "date_type": "published",
        "organizer": "國立臺灣藝術教育館（全國學生美術比賽）",
    },
    {
        "name": "教育部國教署－即時新聞",
        "url": "https://www.k12ea.gov.tw/Tw/News/K12eaNewsLlist?filter=9F92BBB7-0251-4CB7-BF06-82385FD996A0",
        "max_pages": 1,
        "fetch_detail": False,  # 遵守 Crawl-delay: 120 秒，僅抓列表頁以免超出 Actions 15 分鐘限制
        "item": "ul.list_ul a[href*='K12eaNewsDetail']",
        "title": "div.list_title",
        "link": "_self",
        "date": "div.list_subitem",
        "date_type": "published",
        "organizer": "教育部國民及學前教育署",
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
    if effective_delay > 300:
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


def _build_date_from_parts(year: int, month: int, day: int) -> str | None:
    """將年（含民國年）、月、日安全轉換為 ISO 日期字串。"""
    if year <= 0:
        return None
    if year < 1911:
        year += 1911
    if year > 2100:
        return None
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def extract_deadline_from_text(text: str | None) -> str | None:
    """從公告標題或詳細頁內文擷取報名／徵件截止日期（支援區間取結束日與民國／西元年）。

    找不到明確截止語意時回傳 None，絕不猜測或編造日期。
    """
    src = text or ""
    if not src.strip():
        return None

    # 1. 優先比對明確區間「起始日 ~ / 至 / 到 結束日」（取結束日）
    # 1a. 結束日也有完整年份（例：2026/11/23 ~ 2026/12/11、115年11月20日至115年12月25日）
    full_range = re.finditer(
        r"(?:報名|收件|投稿|徵件)[^。\n]{0,40}?"
        r"(?:民國\s*)?\d{2,4}\s*[-/.年]\s*\d{1,2}\s*[-/.月]\s*\d{1,2}\s*日?"
        r"[^~\-至到]{0,20}(?:~|～|至|到|－|-)\s*【?\s*"
        r"((?:民國\s*)?\d{2,4}\s*[-/.年]\s*\d{1,2}\s*[-/.月]\s*\d{1,2})",
        src,
    )
    for m in full_range:
        parsed = parse_date(m.group(1))
        if parsed:
            return parsed

    # 1b. 結束日省略年份、沿用起始年份（例：115年11月24日至12月7日、2026/11/23 ~ 12/11）
    short_range = re.finditer(
        r"(?:報名|收件|投稿|徵件)[^。\n]{0,40}?"
        r"(?:民國\s*)?(\d{2,4})\s*[-/.年]\s*\d{1,2}\s*[-/.月]\s*\d{1,2}\s*日?"
        r"[^~\-至到]{0,20}(?:~|～|至|到)\s*【?\s*"
        r"(\d{1,2})\s*[-/.月]\s*(\d{1,2})",
        src,
    )
    for m in short_range:
        y, mo, d = map(int, m.groups())
        parsed = _build_date_from_parts(y, mo, d)
        if parsed:
            return parsed

    # 2. 明確單一截止日語句（例：報名至116年1月14日止、截止日期：2027-03-15）
    single_patterns = [
        r"(?:報名|收件|投稿|徵件)(?:時間|期限|期間)?[ ：:]*(?:即日起)?(?:至|到|截止[日期時間]*[:：]?)\s*【?\s*"
        r"((?:民國\s*)?\d{2,4}\s*[-/.年]\s*\d{1,2}\s*[-/.月]\s*\d{1,2})",
    ]
    for pat in single_patterns:
        m = re.search(pat, src)
        if m:
            parsed = parse_date(m.group(1))
            if parsed:
                return parsed

    return None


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
    levels: list[str] | str | None = None,
    level_reason: str | None = None,
    category: str | None = None,
    electronics_related: str | None = None,
    typical_month: str | None = None,
    eligibility: str | None = None,
    region_note: str | None = None,
) -> dict:
    """整理成準備寫入資料庫的競賽字典，並自動計算分類、電子科標籤、狀態與升學關聯。"""
    clean_title = (title or "").strip()
    clean_summary = (summary or "").strip()[:300]
    clean_org = (organizer or "").strip()
    text = f"{clean_title} {clean_summary} {clean_org}".strip()
    auto_levels, auto_reason = classify_levels_with_reason(text)

    parsed_levels = parse_levels_value(levels) if levels is not None else []
    if not parsed_levels and level:
        parsed_levels = parse_levels_value(level)
    final_levels = parsed_levels or auto_levels
    final_level = level or derive_level_from_levels(final_levels)
    adm_by_level = admission_notes_by_level(text, final_levels)

    if deadline_source is None and deadline:
        deadline_source = "auto"

    return {
        "title": clean_title,
        "organizer": clean_org or None,
        "url": url.strip(),
        "deadline": deadline,
        "published_at": published_at,
        "level": final_level,
        "levels": final_levels,
        "level_reason": level_reason if level_reason is not None else auto_reason,
        "category": category or classify_category(text),
        "admission": admission_notes(text),
        "admission_junior": adm_by_level["junior"],
        "admission_senior": adm_by_level["senior"],
        "summary": clean_summary,
        "source": source,
        "deadline_source": deadline_source,
        "electronics_related": electronics_related or is_electronics_related(text),
        "typical_month": typical_month or "",
        "eligibility": eligibility or "",
        "region_note": region_note or "",
        "status": compute_status(deadline),
    }


def _fetch_detail_deadline(url: str, src: dict, delay_sec: float) -> str | None:
    """抓取單筆競賽詳細頁嘗試擷取報名截止日；逾時或失敗時回傳 None 不中斷。"""
    time.sleep(delay_sec)
    if urlparse(url).netloc != urlparse(src["url"]).netloc:
        return None
    ok, _, pause = check_robots(url)
    if not ok:
        return None
    time.sleep(max(pause, 2))
    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=False)
        if resp.status_code != 200:
            return None
        resp.raise_for_status()
    except requests.exceptions.RequestException:
        return None

    resp.encoding = resp.apparent_encoding or resp.encoding or "utf-8"
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup.select("nav, header, footer, script, style"):
        tag.decompose()

    detail_sel = src.get("detail_selector") or "main, article, .area-essay, .content, #content"
    main_el = soup.select_one(detail_sel) or soup.body or soup
    detail_text = main_el.get_text(" ", strip=True)
    return extract_deadline_from_text(detail_text)


def merge_similar_rows(rows: list[dict]) -> tuple[list[dict], int]:
    """將同一競賽的多則公告合併，保留較新且資訊較完整的一筆，回傳 (合併後清單, 合併筆數)。"""
    from discovery.lifecycle import lifecycle
    merged_list: list[dict] = []
    merged_count = 0

    for row in rows:
        matched_idx = None
        for idx, existing in enumerate(merged_list):
            if (existing.get("organizer") and row.get("organizer")
                    and existing["organizer"] != row["organizer"]):
                continue
            years = lifecycle(existing)["year"], lifecycle(row)["year"]
            editions = [re.search(r"第\s*(\d+)\s*屆", r["title"]) for r in (existing, row)]
            if all(editions) and editions[0][1] != editions[1][1]:
                continue
            if years[0] != years[1] and (all(years) or not all(editions)):
                continue
            if are_similar_contests(existing["title"], row["title"]):
                matched_idx = idx
                break

        if matched_idx is None:
            merged_list.append(row)
            continue

        merged_count += 1
        existing = merged_list[matched_idx]
        # 比較何者資訊較新／較完整（有 deadline 優先，其次比對 published_at）
        row_score = (row.get("deadline_source") == "manual", 1 if row.get("deadline") else 0, row.get("published_at") or "")
        ext_score = (existing.get("deadline_source") == "manual", 1 if existing.get("deadline") else 0, existing.get("published_at") or "")
        if row_score > ext_score:
            winner, loser = dict(row), existing
        else:
            winner, loser = dict(existing), row

        if winner.get("deadline_source") != "manual" and not winner.get("deadline") and loser.get("deadline"):
            winner["deadline"] = loser["deadline"]
            winner["deadline_source"] = loser.get("deadline_source")
            winner["status"] = compute_status(winner["deadline"])
        if not winner.get("published_at") and loser.get("published_at"):
            winner["published_at"] = loser["published_at"]
        if len(loser.get("summary") or "") > len(winner.get("summary") or ""):
            winner["summary"] = loser["summary"]
        merged_list[matched_idx] = winner

    return merged_list, merged_count


def _page_url(src: dict, page: int) -> str:
    """產生第 page 頁的請求網址。"""
    if page == 1 or not src.get("page_url_template"):
        return src["url"]
    return src["page_url_template"].format(page=page)


def _is_recent_for_detail(published_at: str | None) -> bool:
    """只針對最近 180 天內的公告進一步抓詳細頁，避免對歷年舊文浪費請求。"""
    if not published_at:
        return True
    try:
        pub = date.fromisoformat(published_at)
    except ValueError:
        return True
    return (date.today() - pub) <= timedelta(days=180)


def _request_with_retry(
    url: str,
    max_retries: int = 3,
    retry_delays: tuple[float, ...] = (2.0, 4.0, 8.0),
) -> requests.Response:
    """發送 HTTP GET 請求，失敗時最多重試 3 次並採遞增退避間隔。"""
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            resp.raise_for_status()
            return resp
        except requests.exceptions.RequestException as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                wait = retry_delays[min(attempt, len(retry_delays) - 1)]
                if wait > 0:
                    time.sleep(wait)
    assert last_exc is not None
    raise last_exc


def crawl(src: dict) -> dict:
    """爬取單一來源（含分頁、相關性過濾、同競賽合併與內頁截止日擷取）並寫入資料庫。"""
    result = {
        "name": src.get("name", src.get("url", "未命名來源")),
        "inserted": 0,
        "updated": 0,
        "skipped": 0,
        "merged": 0,
        "pages": 0,
        "error": None,
    }

    ok, msg, wait_sec = check_robots(src["url"])
    if not ok:
        result["error"] = msg
        return result

    effective_delay = max(DELAY, wait_sec)
    raw_max_pages = min(int(src.get("max_pages", 1)), MAX_PAGES_CAP)
    # 若目標網站 Crawl-delay 較長（如國教署 120 秒），限制最多抓 2 頁以確保流程不超時
    if effective_delay >= 60:
        max_pages = min(raw_max_pages, 2)
    elif not src.get("page_url_template"):
        max_pages = 1
    else:
        max_pages = raw_max_pages

    collected_rows: list[dict] = []
    seen_urls: set[str] = set()
    detail_fetches = 0
    max_detail = int(src.get("max_detail", 6))
    allow_detail = src.get("fetch_detail", True) and effective_delay <= 10

    for page in range(1, max_pages + 1):
        time.sleep(effective_delay)
        page_url = _page_url(src, page)

        try:
            resp = _request_with_retry(page_url)
        except requests.exceptions.Timeout:
            if page == 1:
                result["error"] = f"連線逾時（超過 {TIMEOUT} 秒）"
                return result
            break
        except requests.exceptions.HTTPError as exc:
            code = exc.response.status_code if exc.response is not None else "未知"
            if page == 1:
                hint = "（網站可能擋掉雲端主機或 GitHub Actions IP）" if code in (403, 429) else ""
                result["error"] = f"HTTP {code} 錯誤{hint}：{exc}"
                return result
            break
        except requests.exceptions.RequestException as exc:
            if page == 1:
                result["error"] = f"HTTP 請求失敗：{exc}"
                return result
            break

        result["pages"] += 1
        resp.encoding = resp.apparent_encoding or resp.encoding or "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")
        items = soup.select(src["item"])

        if not items:
            if page == 1:
                result["error"] = f"找不到符合 selector `{src['item']}` 的項目（網頁可能已改版）"
                return result
            break

        new_urls_on_page = 0
        for it in items:
            t = it.select_one(src["title"]) if src.get("title") else it
            a = it if src.get("link") == "_self" else it.select_one(src["link"])
            if not t or not a or not a.get("href"):
                continue
            href = a["href"].strip()
            if not href or href.startswith("#") or href.lower().startswith("javascript:"):
                continue

            full_url = urljoin(page_url, href)
            if urlparse(full_url).scheme not in ("http", "https"):
                continue
            if full_url in seen_urls:
                continue
            seen_urls.add(full_url)
            new_urls_on_page += 1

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

            relevant, _ = is_relevant_announcement(title, item_text)
            if not relevant:
                result["skipped"] += 1
                continue

            if src.get("date_from_item"):
                parsed_date = parse_date(item_text)
            else:
                d = it.select_one(src["date"]) if src.get("date") else None
                parsed_date = parse_date(d.get_text(" ", strip=True)) if d else None

            if src.get("date_type") == "published":
                published_at = parsed_date
                deadline = extract_deadline_from_text(title)
            else:
                published_at = None
                deadline = parsed_date

            if (
                deadline is None
                and allow_detail
                and detail_fetches < max_detail
                and _is_recent_for_detail(published_at)
            ):
                deadline = _fetch_detail_deadline(full_url, src, effective_delay)
                detail_fetches += 1

            if src.get("require_deadline") and not deadline:
                result["skipped"] += 1
                continue
            collected_rows.append(
                make_row(
                    title=title,
                    url=full_url,
                    deadline=deadline,
                    organizer=src.get("organizer"),
                    summary=item_text,
                    source=src["name"],
                    published_at=published_at,
                )
            )

        # 若整頁沒有任何新連結（代表該站已翻到底或重複第一頁），停止分頁
        if new_urls_on_page == 0:
            break

    merged_rows, merged_count = merge_similar_rows(collected_rows)
    result["merged"] = merged_count

    for row in merged_rows:
        status = db.upsert(row)
        if status == "inserted":
            result["inserted"] += 1
        else:
            result["updated"] += 1

    return result


def cleanup_stale_noise() -> int:
    """清除資料庫中由舊版爬蟲留下的非競賽雜訊（保留 manual.csv、手動新增與 catalog.csv）。"""
    removed = 0
    with db.conn() as c:
        rows = c.execute(
            "SELECT id, title, summary, source, deadline_source FROM contests"
        ).fetchall()
        for r in rows:
            if r["source"] in ("manual.csv", "手動新增", "手動/CSV", "catalog.csv"):
                continue
            if r["deadline_source"] in ("manual", "catalog"):
                continue
            ok, _ = is_relevant_announcement(r["title"], r["summary"] or "")
            if not ok:
                c.execute("DELETE FROM contests WHERE id = ?", (r["id"],))
                removed += 1
    return removed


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
                "merged": 0,
                "pages": 0,
                "error": f"未預期錯誤：{exc}",
            }
        results.append(res)
        if res["error"]:
            print(f"[失敗] {res['name']} → {res['error']}")
        else:
            extra = []
            if res["skipped"]:
                extra.append(f"過濾雜訊 {res['skipped']} 筆")
            if res["merged"]:
                extra.append(f"合併同競賽 {res['merged']} 筆")
            extra_txt = f"（{'、'.join(extra)}）" if extra else ""
            print(
                f"[成功] {res['name']}（{res['pages']} 頁）→ "
                f"新增 {res['inserted']} 筆、更新 {res['updated']} 筆{extra_txt}"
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


STATUS_JSON = Path(__file__).resolve().parent / "docs" / "data" / "status.json"
TAIPEI_TZ = timezone(timedelta(hours=8))


def _now_taipei_iso() -> str:
    return datetime.now(TAIPEI_TZ).replace(microsecond=0).isoformat()


def save_status_json(results: list[dict], status_path: Path = STATUS_JSON) -> dict:
    """將各來源爬取狀態寫入 docs/data/status.json，失敗時保留上次成功時間。"""
    prev_by_name: dict[str, dict] = {}
    if status_path.exists():
        try:
            prev_data = json.loads(status_path.read_text(encoding="utf-8"))
            for src_item in prev_data.get("sources", []):
                if isinstance(src_item, dict) and src_item.get("name"):
                    prev_by_name[src_item["name"]] = src_item
        except (OSError, json.JSONDecodeError):
            pass

    now_iso = _now_taipei_iso()
    sources_out = []
    for r in results:
        name = r.get("name", "未命名來源")
        prev = prev_by_name.get(name, {})
        ok = not bool(r.get("error"))
        sources_out.append(
            {
                "name": name,
                "last_attempt_at": now_iso,
                "last_success_at": now_iso if ok else prev.get("last_success_at"),
                "last_result": "success" if ok else "failed",
                "item_count": int(r.get("inserted", 0)) + int(r.get("updated", 0)),
                "error": r.get("error"),
            }
        )

    attempted = {row["name"] for row in sources_out}
    sources_out.extend(row for name, row in prev_by_name.items() if name not in attempted)
    payload = {
        "version": 1,
        "updated_at": now_iso,
        "sources": sources_out,
    }
    status_path.parent.mkdir(parents=True, exist_ok=True)
    status_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return payload


if __name__ == "__main__":
    db.init()
    if sys.argv[1:2] == ["--rotate"]:
        from discovery.rotation import select_feeds
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        batch = select_feeds(SOURCES, STATUS_JSON, datetime.now(TAIPEI_TZ), limit)
        if batch:
            results = crawl_all([dict(feed, require_deadline=True) for feed in batch])
            save_status_json(results)
            if all(row.get("error") for row in results):
                raise SystemExit(1)
    elif len(sys.argv) > 1:
        stats = import_csv(sys.argv[1])
        print(f"CSV 匯入完成 → 新增 {stats['inserted']} 筆、更新 {stats['updated']} 筆")
    else:
        results = crawl_all()
        save_status_json(results)
        removed = cleanup_stale_noise()
        total_ins = sum(r["inserted"] for r in results)
        total_upd = sum(r["updated"] for r in results)
        failed = sum(1 for r in results if r["error"])
        print(
            f"全部完成：共新增 {total_ins} 筆、更新 {total_upd} 筆、"
            f"清理舊雜訊 {removed} 筆、失敗來源 {failed} 個"
        )
