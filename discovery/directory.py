"""Build the source directory locally. Domain affiliation is not event evidence."""
import csv
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def build_directory(conn, feeds, catalog=ROOT / "data/catalog.csv"):
    entries = {}
    with catalog.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            url = row["official_url"].strip()
            entries.setdefault(url, []).append((row["name"], row["organizer"],
                                                row["levels"], row["category"]))
    configured = {feed["url"]: feed for feed in feeds}
    with conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS sources (
            url TEXT PRIMARY KEY, host TEXT, affiliation TEXT, configured INTEGER,
            active INTEGER DEFAULT 1)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS topics (
            url TEXT, name TEXT, organizer TEXT, levels TEXT, category TEXT,
            PRIMARY KEY(url,name))""")
        conn.execute("UPDATE sources SET active=0")
        for url in sorted(entries.keys() | configured.keys()):
            parsed = urlsplit(url)
            host = parsed.hostname
            if not host or parsed.scheme not in ("http", "https") or parsed.username is not None:
                raise ValueError("Invalid catalog URL")
            affiliation = ("government" if host.endswith(".gov.tw") else
                           "education" if host.endswith(".edu.tw") else "review")
            conn.execute("""INSERT INTO sources VALUES (?,?,?,?,1)
                ON CONFLICT(url) DO UPDATE SET active=1, configured=excluded.configured,
                affiliation=excluded.affiliation, host=excluded.host""",
                         (url, host, affiliation, int(url in configured)))
            conn.execute("DELETE FROM topics WHERE url=?", (url,))
            feed = configured.get(url, {})
            topics = entries.get(url) or [(feed["name"], feed.get("organizer"), None, None)]
            conn.executemany("INSERT OR IGNORE INTO topics VALUES (?,?,?,?,?)",
                             [(url, *topic) for topic in topics])


if __name__ == "__main__":
    from crawler import SOURCES

    folder = ROOT / ".ai_cache"
    folder.mkdir(exist_ok=True)
    with sqlite3.connect(folder / "sources.sqlite") as database:
        build_directory(database, SOURCES)
        print(database.execute("""SELECT affiliation,count(*),sum(configured)
            FROM sources WHERE active GROUP BY affiliation""").fetchall())
