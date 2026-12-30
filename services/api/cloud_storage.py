"""Authenticated Supabase Storage adapter for private evidence objects."""
import os
import httpx

class SupabaseStorage:
    def __init__(self, token: str):
        self.base = os.environ['SUPABASE_URL'].rstrip('/')
        self.bucket = os.getenv('TRACE_STORAGE_BUCKET', 'trace-private')
        self.headers = {'apikey': os.environ['SUPABASE_PUBLISHABLE_KEY'], 'Authorization': f'Bearer {token}'}

    @property
    def object_base(self):
        return f'{self.base}/storage/v1/object'

    def put(self, path: str, content: bytes, mime: str) -> str:
        url = f'{self.object_base}/{self.bucket}/{path}'
        r = httpx.post(url, headers={**self.headers, 'Content-Type': mime, 'x-upsert': 'true'}, content=content, timeout=30)
        r.raise_for_status(); return path

    def get(self, path: str) -> bytes:
        r = httpx.get(f'{self.object_base}/authenticated/{self.bucket}/{path}', headers=self.headers, timeout=30)
        r.raise_for_status(); return r.content

    def delete(self, path: str) -> None:
        r = httpx.request('DELETE', f'{self.object_base}/{self.bucket}', headers={**self.headers, 'Content-Type':'application/json'}, json={'prefixes':[path]}, timeout=30)
        r.raise_for_status()

    def exists(self, path: str) -> bool:
        r = httpx.head(f'{self.object_base}/authenticated/{self.bucket}/{path}', headers=self.headers, timeout=30)
        if r.status_code == 404:
            return False
        r.raise_for_status()
        return True
