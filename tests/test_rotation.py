from datetime import datetime, timedelta

from crawler import SOURCES, TAIPEI_TZ, save_status_json
from discovery.rotation import select_feeds


def test_rotation(tmp_path):
    path = tmp_path / "status.json"
    now = datetime.now(TAIPEI_TZ)
    first = select_feeds(SOURCES, path, now, 5)
    save_status_json([dict(name=f["name"], error="offline") for f in first], path)
    second = select_feeds(SOURCES, path, now, 5)
    assert not any(f in first for f in second)
    saved = save_status_json([dict(name=f["name"]) for f in second], path)
    assert len(saved["sources"]) == len(SOURCES)
    assert not select_feeds(SOURCES, path, now, 5)
    assert select_feeds(SOURCES, path, now + timedelta(days=1), 10) == second
    assert len(select_feeds(SOURCES, path, now + timedelta(hours=49), 10)) == 10
