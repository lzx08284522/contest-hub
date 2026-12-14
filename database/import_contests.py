"""Read-only SQLite backup and deterministic, private staging export for Trace."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from uuid import uuid4,uuid5,NAMESPACE_URL

ROOT=Path(__file__).resolve().parents[1]


def migrate(source,directory):
    directory.mkdir(parents=True,exist_ok=False)
    backup=directory/"contests.sqlite"
    with closing(sqlite3.connect(source.resolve().as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(backup)) as copy:
        src.backup(copy)
        if copy.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
            raise ValueError("Invalid SQLite backup")
        copy.row_factory=sqlite3.Row
        rows=[dict(r) for r in copy.execute("SELECT * FROM contests ORDER BY id")]
    result=[]
    for row in rows:
        url=row["url"]
        if not url.startswith(("http://","https://")):
            raise ValueError("Review source URL before importing")
        sid=str(uuid5(NAMESPACE_URL,url))
        result.append(dict(id=str(uuid5(NAMESPACE_URL,"trace:contest:"+url)),source_id=sid,
                          title=row["title"],kind="contest",deadline=row.get("deadline"),
                          eligibility=row.get("eligibility") or None,metadata=row))
    if not result or len({r["id"] for r in result})!=len(rows):
        raise ValueError("Empty or duplicate import")
    path=directory/"opportunities.json"
    path.write_text(json.dumps(result,ensure_ascii=False),"utf8")
    actual=json.loads(path.read_text("utf8"))
    if [r["metadata"] for r in actual]!=rows:
        raise ValueError("Snapshot mismatch")
    with closing(sqlite3.connect(directory/"trace-catalog.sqlite")) as out:
        out.execute("PRAGMA foreign_keys=ON")
        out.executescript("""CREATE TABLE sources(id TEXT PRIMARY KEY,url TEXT UNIQUE NOT NULL);
            CREATE TABLE opportunities(id TEXT PRIMARY KEY,source_id TEXT REFERENCES sources,
            title TEXT,kind TEXT,deadline TEXT,eligibility TEXT,metadata TEXT NOT NULL);""")
        with out:
            for r in actual:
                out.execute("INSERT INTO sources VALUES (?,?)",(r["source_id"],r["metadata"]["url"]))
                out.execute("INSERT INTO opportunities VALUES(:id,:source_id,:title,:kind,:deadline,:eligibility,:metadata)",
                            dict(r,metadata=json.dumps(r["metadata"],ensure_ascii=False)))
        migrated={uid:json.loads(meta) for uid,meta in out.execute("SELECT id,metadata FROM opportunities")}
        if migrated!={r["id"]:r["metadata"] for r in result}:
            raise ValueError("Imported content mismatch")
    manifest={"count":len(rows),"sha256":sha256(path.read_bytes()).hexdigest(),"backup_sha256":sha256(backup.read_bytes()).hexdigest()}
    (directory/"verified.json").write_text(json.dumps(manifest),"utf8")
    return manifest


if __name__=="__main__":
    dest=ROOT/".trace-private"/"migration"/uuid4().hex
    print(dest.name,migrate(ROOT/"contests.db",dest)["count"])
