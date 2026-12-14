"""Read-only review flags. Never alter contest records."""
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

from parsers.contest_analyzer import compute_contest_fingerprint


def audit(rows):
    seen = set()
    issues = []
    for row in rows:
        flags = []
        deadline = row.get("deadline")
        if deadline:
            try:
                date.fromisoformat(deadline)
            except (TypeError, ValueError):
                flags.append("invalid_date")
            if deadline == row.get("published_at"):
                flags.append("publication_match")
            if re.search("修正意見|指定曲|得獎名單|評審名單|成績公告", row.get("title") or ""):
                flags.append("possible_non_registration")
        else:
            flags.append("unknown_deadline")
        if not str(row.get("url") or "").startswith(("https://", "http://")):
            flags.append("missing_source")
        key = compute_contest_fingerprint(row)
        if key in seen:
            flags.append("possible_duplicate")
        seen.add(key)
        if flags:
            issues.append(dict(id=row.get("id"), flags=flags))
    counts = Counter(f for issue in issues for f in issue["flags"])
    return dict(total=len(rows), flagged=len(issues), counts=dict(counts), issues=issues)


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "docs/data/contests.json"
    report = audit(json.loads(path.read_text("utf8"))["items"])
    print(json.dumps(report))
