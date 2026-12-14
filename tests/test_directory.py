import sqlite3

from crawler import SOURCES
from discovery.directory import build_directory


def test_catalog_and_crawlers():
    conn = sqlite3.connect(":memory:")
    for _ in range(2):
        build_directory(conn, SOURCES)
    urls = conn.execute("SELECT url FROM sources WHERE configured AND active")
    assert {row[0] for row in urls} == {s["url"] for s in SOURCES}
    assert conn.execute("SELECT COUNT(*) FROM topics").fetchone()[0] >= 60
    assert conn.execute("SELECT 1 FROM sources WHERE affiliation='review'").fetchone()
    assert not conn.execute("""SELECT url FROM sources
        EXCEPT SELECT url FROM topics""").fetchall()
