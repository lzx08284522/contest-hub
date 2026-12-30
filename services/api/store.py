"""Private, local Trace store. Never open or mutate the legacy competition DB here."""
import hashlib
import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = """
CREATE TABLE IF NOT EXISTS model_attempts(
 id INTEGER PRIMARY KEY, provider TEXT NOT NULL, model TEXT NOT NULL,
 day TEXT NOT NULL, started REAL NOT NULL, outcome TEXT NOT NULL, retry_at REAL DEFAULT 0);
CREATE INDEX IF NOT EXISTS model_day ON model_attempts(provider,day);
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE, salt BLOB, digest BLOB);
CREATE TABLE IF NOT EXISTS recovery(owner TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS backups(owner TEXT REFERENCES users(id) ON DELETE CASCADE,digest TEXT NOT NULL,PRIMARY KEY(owner,digest));
CREATE TABLE IF NOT EXISTS sessions(hash TEXT PRIMARY KEY, owner TEXT REFERENCES users ON DELETE CASCADE, expires REAL);
CREATE TABLE IF NOT EXISTS entries(
 owner TEXT NOT NULL REFERENCES users ON DELETE CASCADE, kind TEXT NOT NULL, id TEXT NOT NULL,
 doc TEXT NOT NULL CHECK(json_valid(doc)), changed REAL NOT NULL, PRIMARY KEY(owner,kind,id));
CREATE INDEX IF NOT EXISTS by_date ON entries(owner,kind,changed);
CREATE TABLE IF NOT EXISTS attachments(
 owner TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'records' CHECK(kind='records'),
 record_id TEXT NOT NULL, id TEXT PRIMARY KEY, mime TEXT NOT NULL, content BLOB NOT NULL,
 FOREIGN KEY(owner,kind,record_id) REFERENCES entries(owner,kind,id) ON DELETE CASCADE);
CREATE INDEX IF NOT EXISTS by_record ON attachments(owner,record_id);
CREATE TABLE IF NOT EXISTS revisions(
 owner TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'records', record_id TEXT NOT NULL,
 doc TEXT NOT NULL, changed REAL NOT NULL,
 FOREIGN KEY(owner,kind,record_id) REFERENCES entries(owner,kind,id) ON DELETE CASCADE);
"""


@contextmanager
def connection(path):
    if os.getenv('TRACE_DB_MODE') == 'postgres':
        from .postgres_store import connection as pg_connection
        with pg_connection() as db:
            yield db
        return
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            yield db
    finally:
        db.close()


def initialize(path):
    if os.getenv('TRACE_DB_MODE') == 'postgres':
        schema = (Path(__file__).with_name('postgres_schema.sql')).read_text(encoding='utf-8')
        from .postgres_store import connection as pg_connection
        with pg_connection() as db:
            db.executescript(schema)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with connection(path) as db:
        db.executescript(SCHEMA)


def password_hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=2, maxmem=64*1024*1024)


def fingerprint(token):
    return hashlib.sha256(token.encode()).hexdigest()


def local_auth(db, email, password, register):
    if register:
        salt = secrets.token_bytes(16)
        try:
            db.execute("INSERT INTO users VALUES(?,?,?,?)",
                       (str(uuid4()), email, salt, password_hash(password,salt)))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "此信箱已註冊，請切換至登入") from None
    row = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if not row or not secrets.compare_digest(password_hash(password,row['salt']),row['digest']):
        raise HTTPException(401, "電子郵件或密碼不正確，首次使用請先註冊")
    token = secrets.token_urlsafe(40)
    db.execute("DELETE FROM sessions WHERE expires<=?", (time.time(),))
    db.execute("INSERT INTO sessions VALUES(?,?,?)", (fingerprint(token),row["id"],time.time()+86400))
    return {"access_token":token,"expires_in":86400,"token_type":"bearer"}


def find(db, owner, kind, key):
    row = db.execute("SELECT doc FROM entries WHERE owner=? AND kind=? AND id=?",
                     (owner,kind,key)).fetchone()
    if row is None:
        raise HTTPException(404, "找不到資料")
    return row[0] if isinstance(row[0], (dict, list)) else json.loads(row[0])


def listing(db,owner,kind):
    rows = db.execute("SELECT id,doc FROM entries WHERE owner=? AND kind=? ORDER BY changed DESC",
                      (owner,kind))
    return [dict(r["doc"] if isinstance(r["doc"], (dict, list)) else json.loads(r["doc"]),id=r["id"]) for r in rows]


def save(db,owner,kind,key,data,update=False):
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
    if update:
        old = find(db,owner,kind,key)
        if kind=="records":
            db.execute("INSERT INTO revisions(owner,record_id,doc,changed) VALUES(?,?,?,?)",
                       (owner,key,json.dumps(old,ensure_ascii=False),time.time()))
    for field,table in [("project_id","projects"),("record_id","records")]:
        if data.get(field):
            find(db,owner,table,data[field])
    db.execute("""INSERT INTO entries VALUES(?,?,?,?,?)
                ON CONFLICT(owner,kind,id) DO UPDATE SET doc=excluded.doc, changed=excluded.changed""",
               (owner,kind,key,json.dumps(data,ensure_ascii=False),time.time()))
    return dict(data,id=key)


def remove(db,owner,kind,key):
    db.execute("BEGIN IMMEDIATE")
    find(db,owner,kind,key)
    if kind=="records":
        db.execute("DELETE FROM entries WHERE owner=? AND kind='ai_jobs' AND json_extract(doc,'$.record_id')=?",(owner,key))
    for table,field in [("projects","project_id"),("records","record_id")]:
        if kind==table and db.execute("SELECT 1 FROM entries WHERE owner=? AND json_extract(doc,?)=?",
                                      (owner,"$."+field,key)).fetchone():
            raise HTTPException(409,"請先解除關聯")
    db.execute("DELETE FROM entries WHERE owner=? AND kind=? AND id=?", (owner,kind,key))
