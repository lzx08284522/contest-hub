"""Supabase Storage adapter. It is opt-in; local SQLite/files remain the default."""
import os
import httpx

class SupabaseStorage:
    def __init__(self, token: str):
        self.base = os.environ['SUPABASE_URL'].rstrip('/')
        self.bucket = os.getenv('TRACE_STORAGE_BUCKET', 'trace-private')
        self.headers = {'apikey': os.environ['SUPABASE_PUBLISHABLE_KEY'], 'Authorization': f'Bearer {token}'}

    def put(self, path: str, content: bytes, mime: str) -> str:
        url = f'{self.base}/storage/v1/object/{self.bucket}/{path}'
        r = httpx.post(url, headers={**self.headers, 'Content-Type': mime, 'x-upsert': 'true'}, content=content, timeout=30)
        r.raise_for_status(); return path

    def get(self, path: str) -> bytes:
        r = httpx.get(f'{self.base}/storage/v1/object/authenticated/{self.bucket}/{path}', headers=self.headers, timeout=30)
        r.raise_for_status(); return r.content

    def delete(self, path: str) -> None:
        r = httpx.delete(f'{self.base}/storage/v1/object/{self.bucket}', headers={**self.headers, 'Content-Type':'application/json'}, json={'prefixes':[path]}, timeout=30)
        r.raise_for_status()
