"""Local snapshot and restore drill, never writes to the active database."""
import hashlib
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]/".trace-private"


def snapshot(source,folder):
    folder.mkdir(exist_ok=True,parents=True)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    target=folder/f"trace-{stamp}.sqlite"
    target.touch(mode=0o600,exist_ok=False)
    with closing(sqlite3.connect(source.resolve().as_uri()+"?mode=ro",uri=True)) as origin, \
         closing(sqlite3.connect(target)) as copy, closing(sqlite3.connect(":memory:")) as restored:
        origin.backup(copy)
        copy.backup(restored)
        for db in (copy,restored):
            if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchone():
                raise RuntimeError("Backup consistency check failed")
        for table in ("users","entries","attachments","revisions","sessions","recovery","backups"):
            query=f"SELECT count(*) FROM {table}"
            if copy.execute(query).fetchone()!=restored.execute(query).fetchone():
                raise RuntimeError("Restore mismatch")
    with target.open("rb") as stream:
        digest=hashlib.file_digest(stream,"sha256").hexdigest()
    target.with_suffix(".sha256").write_text(digest,"ascii")
    return target


if __name__=="__main__":
    snapshot(ROOT/"local.sqlite",ROOT/"backups")
    print("SQLite backup + in-memory restore + integrity + references PASS")
