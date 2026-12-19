begin;
create table public.studio_drafts (
 owner_id uuid primary key references auth.users on delete cascade,
 revision bigint not null check (revision > 0),
 content jsonb not null check (jsonb_typeof(content)='object'),
 updated_at timestamptz not null default now()
);
alter table public.studio_drafts enable row level security;
create policy own_draft on public.studio_drafts for all to authenticated
 using(owner_id=(select auth.uid())) with check(owner_id=(select auth.uid()));
revoke all on public.studio_drafts from anon;
grant select,insert,update,delete on public.studio_drafts to authenticated;
update storage.buckets
set allowed_mime_types=array_append(allowed_mime_types,'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
where id='trace-private' and public=false
 and not ('application/vnd.openxmlformats-officedocument.wordprocessingml.document'=any(allowed_mime_types));
commit;
