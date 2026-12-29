"""PostgreSQL entry store used when TRACE_DB_URL is configured.

The existing SQLite store remains the default. This module deliberately uses
the same owner/kind/id contract so migration can be enabled without changing
record identifiers or issue_id relationships.
"""
import json
import os
from contextlib import contextmanager

def enabled() -> bool:
    return bool(os.getenv('TRACE_DB_URL'))

@contextmanager
def connection():
    if not enabled():
        raise RuntimeError('TRACE_DB_URL is not configured; SQLite remains active')
    import psycopg
    with psycopg.connect(os.environ['TRACE_DB_URL']) as db:
        yield db

def list_entries(owner: str, kind: str) -> list[dict]:
    with connection() as db, db.cursor() as cur:
        cur.execute('select id, doc from trace_entries where owner=%s and kind=%s order by changed desc', (owner, kind))
        return [dict(row[1], id=row[0]) for row in cur.fetchall()]

def save_entry(owner: str, kind: str, key: str, data: dict) -> dict:
    with connection() as db, db.cursor() as cur:
        cur.execute('''insert into trace_entries(owner,kind,id,doc,changed)
                       values (%s,%s,%s,%s::jsonb,extract(epoch from now()))
                       on conflict(owner,kind,id) do update set doc=excluded.doc,changed=excluded.changed''',
                    (owner, kind, key, json.dumps(data, ensure_ascii=False)))
    return dict(data, id=key)
