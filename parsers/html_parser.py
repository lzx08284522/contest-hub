"""HTML 公告與表格解析器（支援民國年、跨年度日期與 PDF 附件擷取）。"""

from __future__ import annotations

import re
from datetime import date
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def parse_taiwan_date(text: str | None) -> str | None:
    """解析西元或民國日期字串為 YYYY-MM-DD；無法解析回傳 None。"""
    if not text:
        return None
    s = str(text).strip()

    # 西元：2027-03-15 / 2027/3/15 / 2027年3月15日
    m = re.search(r"((?:19|20)\d{2})\s*[-/年.]\s*(\d{1,2})\s*[-/月.]\s*(\d{1,2})", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return date(y, mo, d).isoformat()
        except ValueError:
            return None

    # 民國：115年3月15日 / 115/03/15 / 115.3.15
    m2 = re.search(r"(?:民國\s*)?(\d{2,3})\s*[-/年.]\s*(\d{1,2})\s*[-/月.]\s*(\d{1,2})", s)
    if m2:
        y = int(m2.group(1)) + 1911
        mo, d = int(m2.group(2)), int(m2.group(3))
        try:
            return date(y, mo, d).isoformat()
        except ValueError:
            return None

    return None


def extract_stage_dates(text: str) -> dict[str, str | None]:
    """從公告內文或表格擷取多階段日期（絕不將公告發布日當成報名截止日）。"""
    stages: dict[str, str | None] = {
        "registration_start": None,
        "deadline": None,
        "submission_deadline": None,
        "preliminary_date": None,
        "semifinal_date": None,
        "final_date": None,
    }
    patterns = {
        "registration_start": r"報名(?:開始|起日|時間)[^\n]{0,20}?((?:(?:19|20)\d{2}|\d{2,3})\s*[-/年.]\s*\d{1,2}\s*[-/月.]\s*\d{1,2})",
        "deadline": r"\u5831\u540d(?:\u622a\u6b62(?:\u65e5\u671f|\u6642\u9593|\u65e5)?|\u81f3)[ \t\uff1a:\u70ba\u81f3\u6c11\u570b]*((?:(?:19|20)\d{2}|\d{2,3})\s*[-/年.]\s*\d{1,2}\s*[-/月.]\s*\d{1,2})",
        "submission_deadline": r"(?:作品繳交|交件截止|收件截止)[^\n]{0,20}?((?:(?:19|20)\d{2}|\d{2,3})\s*[-/年.]\s*\d{1,2}\s*[-/月.]\s*\d{1,2})",
        "preliminary_date": r"初賽(?:日期|時間)?[^\n]{0,20}?((?:(?:19|20)\d{2}|\d{2,3})\s*[-/年.]\s*\d{1,2}\s*[-/月.]\s*\d{1,2})",
        "semifinal_date": r"複賽(?:日期|時間)?[^\n]{0,20}?((?:(?:19|20)\d{2}|\d{2,3})\s*[-/年.]\s*\d{1,2}\s*[-/月.]\s*\d{1,2})",
        "final_date": r"決賽(?:日期|時間)?[^\n]{0,20}?((?:(?:19|20)\d{2}|\d{2,3})\s*[-/年.]\s*\d{1,2}\s*[-/月.]\s*\d{1,2})",
    }
    for key, pat in patterns.items():
        values = {parse_taiwan_date(m.group(1)) for m in re.finditer(pat, text)}
        if len(values) == 1:
            stages[key] = values.pop()
    return stages


def parse_announcement_html(html: str, base_url: str = "") -> dict[str, Any]:
    """解析 HTML 公告，擷取純文字、表格鍵值、PDF 附件連結與多階段日期。"""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    title = (soup.title.get_text(" ", strip=True) if soup.title else "").strip()
    h1 = soup.find("h1")
    if h1 and h1.get_text(strip=True):
        title = h1.get_text(" ", strip=True)

    tables: list[dict[str, str]] = []
    for table in soup.find_all("table"):
        row_map: dict[str, str] = {}
        for tr in table.find_all("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
            if len(cells) >= 2 and cells[0]:
                row_map[cells[0]] = " ".join(cells[1:])
        if row_map:
            tables.append(row_map)

    pdf_links: list[str] = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if ".pdf" in href.lower():
            pdf_links.append(urljoin(base_url, href) if base_url else href)

    text = "\n".join(line.strip() for line in soup.get_text("\n").splitlines() if line.strip())
    table_lines = "\n".join(f"{k}：{v}" for t in tables for k, v in t.items())
    stages = extract_stage_dates(f"{text}\n{table_lines}")

    return {
        "title": title,
        "text": text,
        "tables": tables,
        "pdf_links": list(dict.fromkeys(pdf_links)),
        "stages": stages,
    }
