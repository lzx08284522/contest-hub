-- Trace cloud schema (Supabase/PostgreSQL). Run with the Supabase SQL editor.
create extension if not exists pgcrypto;
create table if not exists trace_entries (
  owner uuid not null references auth.users(id) on delete cascade,
  kind text not null, id text not null, doc jsonb not null,
  changed double precision not null, primary key(owner, kind, id)
);
create index if not exists trace_entries_date on trace_entries(owner, kind, changed desc);
create table if not exists trace_attachments (
  owner uuid not null references auth.users(id) on delete cascade,
  kind text not null default 'records', record_id text not null,
  id text primary key, mime text not null, object_path text not null,
  created_at timestamptz not null default now()
);
create index if not exists trace_attachments_record on trace_attachments(owner, record_id);
create table if not exists trace_revisions (
  owner uuid not null references auth.users(id) on delete cascade,
  kind text not null default 'records', record_id text not null,
  doc jsonb not null, changed double precision not null
);
alter table trace_entries enable row level security;
alter table trace_attachments enable row level security;
alter table trace_revisions enable row level security;
drop policy if exists trace_entries_owner on trace_entries;
create policy trace_entries_owner on trace_entries for all using (owner = auth.uid()) with check (owner = auth.uid());
drop policy if exists trace_attachments_owner on trace_attachments;
create policy trace_attachments_owner on trace_attachments for all using (owner = auth.uid()) with check (owner = auth.uid());
drop policy if exists trace_revisions_owner on trace_revisions;
create policy trace_revisions_owner on trace_revisions for all using (owner = auth.uid()) with check (owner = auth.uid());

-- Compatibility tables used by the existing API routes. ``doc`` keeps the
-- flexible Trace record shape (including PDCA and issue_id) without dropping
-- old records during migration.
create table if not exists users (id text primary key, email text unique, salt bytea, digest bytea);
create table if not exists sessions (hash text primary key, owner text references users(id) on delete cascade, expires double precision);
create table if not exists entries (owner text not null, kind text not null, id text not null, doc jsonb not null, changed double precision not null, primary key(owner,kind,id));
create index if not exists entries_owner_kind_changed on entries(owner,kind,changed desc);
create table if not exists attachments (owner text not null, kind text not null default 'records', record_id text not null, id text primary key, mime text not null, content bytea, object_path text);
create index if not exists attachments_owner_record on attachments(owner,record_id);
create table if not exists revisions (owner text not null, kind text not null default 'records', record_id text not null, doc jsonb not null, changed double precision not null);
