# Trace. Cloud Deployment Implementation

## Local/cloud split

SQLite remains the default when `TRACE_DB_URL` is absent. Setting it enables
the PostgreSQL entry adapter in `services/api/cloud_db.py`; no local database
is uploaded automatically.

## PostgreSQL

Run `services/api/postgres_schema.sql` in a Supabase SQL editor. The schema
keeps `owner`, `kind`, `id`, JSON document content, attachments, revisions,
PDCA fields and `issue_id` inside the document unchanged. RLS policies require
`owner = auth.uid()` for every row operation.

## Storage

`services/api/cloud_storage.py` uses Supabase authenticated Storage REST calls.
The bucket name is configured by `TRACE_STORAGE_BUCKET`; it never falls back
to a public URL.

## Render

`Dockerfile.trace` runs the Trace FastAPI app on Render's `PORT`, bound to
`0.0.0.0`. `render.yaml` declares only non-secret values; Supabase values are
`sync: false` and must be entered in the Render dashboard.
