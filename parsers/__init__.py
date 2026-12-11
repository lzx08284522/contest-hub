"""Stage G: 競賽公告、HTML/PDF 簡章解析與混合分析模組。"""

from parsers.contest_analyzer import ContestAnalyzer, compute_contest_fingerprint, deduplicate_contests
from parsers.html_parser import parse_announcement_html, parse_taiwan_date
from parsers.pdf_parser import extract_pdf_text

__all__ = [
    "ContestAnalyzer",
    "compute_contest_fingerprint",
    "deduplicate_contests",
    "extract_pdf_text",
    "parse_announcement_html",
    "parse_taiwan_date",
]
