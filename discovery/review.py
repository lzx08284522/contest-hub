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


def check(row):
    url = row["url"]
    if not (urlsplit(url).hostname or "").endswith((".gov.tw", ".edu.tw")):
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
        page = parse_bundle(raw, url, {})
        return verify_text(page["text"], row["deadline"]) or "review"


if __name__ == "__main__":
    today = datetime.now(TAIPEI_TZ).date().isoformat()
    with (ROOT / "data/manual.csv").open(encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            if row["deadline"] < today:
                continue
            try:
                print(row["title"], check(row))
            except Exception as exc:
                print(row["title"], type(exc).__name__)
            time.sleep(2)
