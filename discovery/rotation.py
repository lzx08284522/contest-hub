"""Select the least recently attempted HTTP feeds without consuming API credits."""
import json
from datetime import datetime, timedelta


def select_feeds(feeds, path, now, limit):
    if limit < 1:
        raise ValueError("limit must be positive")
    try:
        records = json.loads(path.read_text(encoding="utf8"))["sources"]
        history = {r["name"]: r for r in records}
    except (OSError, ValueError, TypeError, KeyError):
        history = {}
    due = []
    for feed in feeds:
        record = history.get(feed["name"], {})
        try:
            last = datetime.fromisoformat(record["last_attempt_at"])
            age = now - last
        except (KeyError, ValueError, TypeError):
            age = timedelta.max
        interval = 48 if record.get("last_result") == "failed" else 20
        if age >= timedelta(hours=interval):
            due.append((age, feed))
    due.sort(key=lambda pair: pair[0], reverse=True)
    return [feed for _, feed in due[:limit]]
