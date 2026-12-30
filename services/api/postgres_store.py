"""Small DB-API compatibility layer for the existing Trace route modules.

Routes continue to use ``store.connection`` and parameterized statements. The
adapter translates the small SQLite dialect subset used by Trace, while the
schema keeps the existing table names so no route silently falls back to a
second data model.
"""
import os
import re
from contextlib import contextmanager

class Row(dict):
    __getattr__ = dict.__getitem__
    def __getitem__(self, key):
        if isinstance(key, int): return tuple(self.values())[key]
        return super().__getitem__(key)

class Result:
    def __init__(self, cursor): self.cursor = cursor
    def fetchone(self):
        row = self.cursor.fetchone(); return None if row is None else Row(row)
    def fetchall(self): return [Row(x) for x in self.cursor.fetchall()]
    def __iter__(self): return iter(self.fetchall())
    @property
    def rowcount(self): return self.cursor.rowcount

def translate(sql):
    sql = sql.replace('BEGIN IMMEDIATE', 'BEGIN')
    sql = re.sub(r"json_extract\((\w+),\s*'\$\.([A-Za-z0-9_]+)'\)", r"\1->>'\2'", sql)
    sql = sql.replace('INSERT OR IGNORE INTO users(id) VALUES(?)', 'INSERT INTO users(id) VALUES(?) ON CONFLICT DO NOTHING')
    sql = sql.replace('INSERT OR IGNORE', 'INSERT').replace('INSERT OR REPLACE', 'INSERT')
    sql = re.sub(r'\bjson_extract\(doc,\s*\?\)', "doc #>> ARRAY[REPLACE(?,'$.','')]", sql)
    sql = sql.replace('?', '%s')
    # SQLite stores JSON as text; PostgreSQL uses jsonb columns.
    if 'INSERT INTO entries' in sql:
        sql = sql.replace('VALUES(%s,%s,%s,%s,%s)', 'VALUES(%s,%s,%s,%s::jsonb,%s)')
        sql = sql.replace('VALUES (%s,%s,%s,%s,%s)', 'VALUES (%s,%s,%s,%s::jsonb,%s)')
    if 'INSERT INTO revisions' in sql:
        sql = re.sub(r'VALUES\s*\(%s,%s,%s,%s\)', 'VALUES(%s,%s,%s::jsonb,%s)', sql)
    return sql

class Database:
    def __init__(self, raw): self.raw = raw
    def execute(self, sql, params=()):
        cur = self.raw.cursor(); cur.execute(translate(sql), params); return Result(cur)
    def executemany(self, sql, params):
        cur = self.raw.cursor(); cur.executemany(translate(sql), params); return Result(cur)
    def executescript(self, sql):
        for statement in sql.split(';'):
            if statement.strip(): self.raw.execute(statement)
    def __enter__(self): return self
    def __exit__(self, typ, value, tb):
        if typ: self.raw.rollback()
        else: self.raw.commit()
        self.raw.close()
    @property
    def in_transaction(self): return True

@contextmanager
def connection():
    if not os.getenv('TRACE_DB_URL'):
        raise RuntimeError('TRACE_DB_MODE=postgres requires TRACE_DB_URL')
    import psycopg
    raw = psycopg.connect(os.environ['TRACE_DB_URL'], row_factory=psycopg.rows.dict_row)
    db = Database(raw)
    try:
        yield db
        raw.commit()
    except Exception:
        raw.rollback(); raise
    finally: raw.close()
