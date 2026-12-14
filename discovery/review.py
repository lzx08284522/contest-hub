"""Read-only HTTP source check for current manual rows. No model calls or DB writes."""
import csv
import re
import time
from datetime import datetime
from urllib.parse import urlsplit

import requests

from crawler import HEADERS, TAIPEI_TZ, check_robots
from discovery.directory import ROOT
from parsers.bundle import parse_bundle
from parsers.pdf_parser import extract_pdf_text
from parsers.html_parser import parse_taiwan_date

REGISTRATION = re.compile(
    r"報名(?:時間|期間|期限|截止日?|至)[：: ]*(?:即日起至|至)?(?:民國)?"
    r"((?:20\d\d|1\d\d)[年./-]\d{1,2}[月./-]\d{1,2}日?)"
)


def verify_text(text, deadline):
    evidence = []
    compact = "".join(text.split())
    for match in REGISTRATION.finditer(compact):
        if match.group().startswith(("報名時間", "報名期間")) and "至" not in match.group():
            continue
        if parse_taiwan_date(match[1]) == deadline:
            evidence.append(match[0])
    return evidence


def reviewed_evidence(row, text):
    quote = "".join((row.get("deadline_evidence") or "").split())
    if not quote:
        return verify_text(text, row["deadline"])
    if quote not in "".join(text.split()):
        return []
    dates = re.findall(r"(?:20\d{2}|1\d{2})[年/.\-]\d{1,2}[月/.\-]\d{1,2}", quote)
    if match := re.match(r"(\d{2})[.](\d{2})(20\d{2})/[A-Z]{3}報名截止", quote):
        month, day, year = match.groups()
        dates = [f"{year}-{month}-{day}"]
    if dates and parse_taiwan_date(dates[-1]) == row["deadline"]:
        return [quote]
    return []


def check(row, analyze=None):
    url = row["url"]
    host = urlsplit(url).hostname or ""
    if not (host.endswith((".gov.tw", ".edu.tw")) or host in {"www.nobelinvention.com", "www.cacet.org"}):
        return "review"
    ok, _, delay = check_robots(url)
    if not ok:
        return "robots_unavailable_or_blocked"
    time.sleep(max(delay, 2))
    with requests.get(url, headers=HEADERS, timeout=12, allow_redirects=False, stream=True) as response:
        if response.status_code != 200:
            return f"http_{response.status_code}"
        raw = response.raw.read(2_000_001, decode_content=True)
        if len(raw) > 2_000_000:
            return "too_large"
        text = extract_pdf_text(raw) if raw.startswith(b"%PDF-") else parse_bundle(raw, url, {})["text"]
        evidence = reviewed_evidence(row, text)
        if not evidence:
            return "review"
        if analyze:
            return analyze(row, evidence)
        return "source_matched"


def run_review(supplement=False, gemini=False):
    """Advisory only. Never let search results or model output update the database."""
    from ai.config import AIConfig
    from discovery.search_provider import get_search_provider
    from dataclasses import replace
    import os
    import json

    today = datetime.now(TAIPEI_TZ).date().isoformat()
    summary = []
    model = None
    search = None
    if gemini or supplement:
        config = AIConfig.from_env()
        if gemini and config.enabled and config.provider == "gemini" and config.gemini_api_key:
            from ai.gemini_provider import GeminiAIProvider
            model = GeminiAIProvider(replace(config, max_retries=1))
        if supplement and os.getenv("SEARCH_PROVIDER") == "tavily" and os.getenv("TAVILY_API_KEY"):
            search = get_search_provider()

    def analyze(row, quotes):
        nonlocal model
        if model is None:
            return "source_matched_ai_unavailable" if gemini else "source_matched"
        try:
            response = model.generate_json(
                "從競賽原文擷取截止日期，僅輸出 JSON deadline (YYYY-MM-DD)，不明填 null。"
                + row["title"] + " " + " ".join(quotes))
            return "source_ai_agree" if response.data.get("deadline") == row["deadline"] else "review_ai"
        except Exception:
            model = None
            return "source_matched_ai_error"

    with (ROOT / "data/manual.csv").open(encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            if row["deadline"] < today:
                continue
            record = {"title": row["title"], "day": today}
            try:
                record["status"] = check(row, analyze)
            except Exception as error:
                record["status"] = type(error).__name__
            if search and not record["status"].startswith("source"):
                try:
                    results = search.search(row["title"] + " 報名截止 site:edu.tw", 3)
                    record["candidate_hosts"] = sorted({urlsplit(r.url).hostname for r in results
                        if (urlsplit(r.url).hostname or "").endswith((".edu.tw", ".gov.tw"))})
                except Exception:
                    record["search_error"] = True
                    search = None
            summary.append(record)
            print(record["title"], record["status"])
            time.sleep(2)
    folder = ROOT / ".ai_cache"
    folder.mkdir(exist_ok=True)
    tmp = folder / "review.tmp"
    tmp.write_text(json.dumps(summary, ensure_ascii=False, indent=2), "utf8")
    tmp.replace(folder / "review.json")
    return summary


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--supplement", action="store_true")
    parser.add_argument("--gemini", action="store_true")
    options = parser.parse_args()
    run_review(options.supplement, options.gemini)
