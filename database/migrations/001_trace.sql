-- Supabase migration. Apply once to an empty project after reviewing the target.
begin;
create table public.sources (
 id uuid primary key default gen_random_uuid(), url text unique not null check(url ~ '^https?://'),
 original_notice text, verified_at timestamptz, publisher text
);
create table public.opportunities (
 id uuid primary key default gen_random_uuid(), source_id uuid not null references public.sources,
 title text not null check(length(trim(title)) > 0), kind text not null,
 registration_start date, deadline date, occurs_at timestamptz, fee_ntd int check(fee_ntd >= 0),
 eligibility text, metadata jsonb not null default '{}', unique(source_id,title),
 check(deadline >= registration_start)
);
create index opportunities_deadline on public.opportunities(deadline);
alter table public.sources enable row level security;
alter table public.opportunities enable row level security;
revoke all on public.sources,public.opportunities from anon, authenticated;
grant select on public.sources,public.opportunities to anon, authenticated;
create policy public_sources on public.sources for select to anon, authenticated using (true);
create policy public_opportunities on public.opportunities for select to anon, authenticated using (true);

create table public.profiles (
 owner_id uuid primary key references auth.users on delete cascade, display_name text, school text,
 grade text, interests text[] default '{}', preferences jsonb default '{}'
);
create table public.projects (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users on delete cascade,
 title text not null check(length(trim(title))>0), description text, unique(owner_id,id)
);
create table public.records (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users on delete cascade,
 project_id uuid, title text not null, occurred_at timestamptz not null,
 raw_text text not null default '', content jsonb not null default '{}', confirmed_content jsonb,
 draft boolean not null default true, updated_at timestamptz not null default now(),
 unique(owner_id,id), foreign key(owner_id,project_id) references public.projects(owner_id,id)
);
create index records_timeline on public.records(owner_id,occurred_at desc);
create table public.evidence (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null, record_id uuid not null,
 object_path text not null unique check(split_part(object_path,'/',1)=owner_id::text),
 mime text not null, byte_size int not null check(byte_size between 1 and 10485760),
 foreign key(owner_id,record_id) references public.records(owner_id,id) on delete cascade
);
create table public.calendar_events (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users on delete cascade,
 title text not null, starts_at timestamptz not null, ends_at timestamptz check(ends_at>=starts_at),
 status text not null check(status in ('planned','active','done')), kind text not null,
 record_id uuid, project_id uuid, opportunity_id uuid references public.opportunities,
 foreign key(owner_id,record_id) references public.records(owner_id,id),
 foreign key(owner_id,project_id) references public.projects(owner_id,id)
);
create index calendar_dates on public.calendar_events(owner_id,starts_at);
create table public.tags (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users on delete cascade,
 name text not null, unique(owner_id,name), unique(owner_id,id)
);
create table public.record_tags (
 owner_id uuid not null, record_id uuid not null, tag_id uuid not null,
 primary key(owner_id,record_id,tag_id),
 foreign key(owner_id,record_id) references public.records(owner_id,id) on delete cascade,
 foreign key(owner_id,tag_id) references public.tags(owner_id,id) on delete cascade
);
create table public.goals (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users on delete cascade,
 university text not null, department text not null, channel text, admission_year int,
 official_url text, criteria text, check(criteria is null or official_url is not null)
);
create table public.enrollments (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users on delete cascade,
 opportunity_id uuid not null references public.opportunities, status text not null,
 unique(owner_id,opportunity_id)
);
create table public.exports (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users on delete cascade,
 format text not null check(format in ('pdf','docx','zip','ics')), created_at timestamptz default now(),
 selection jsonb not null
);
create table public.ai_jobs (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null, record_id uuid not null,
 task text not null, input_snapshot jsonb not null, model text, output jsonb, error_code text,
 confirmed_at timestamptz, created_at timestamptz default now(),
 foreign key(owner_id,record_id) references public.records(owner_id,id) on delete cascade
);
create table public.record_revisions (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null, record_id uuid not null,
 snapshot jsonb not null, created_at timestamptz not null default now(),
 foreign key(owner_id,record_id) references public.records(owner_id,id) on delete cascade
);
create table public.notifications (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users on delete cascade,
 title text not null, due_at timestamptz not null, read_at timestamptz
);
do $$
declare tab text;
begin
 foreach tab in array array['profiles','projects','records','evidence','calendar_events','tags','record_tags',
 'goals','enrollments','exports','ai_jobs','record_revisions','notifications'] loop
   execute format('alter table public.%I enable row level security',tab);
   execute format('revoke all on public.%I from anon, authenticated',tab);
   execute format('grant select,insert,update,delete on public.%I to authenticated', tab);
   execute format('create policy owner_only on public.%I to authenticated using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()))',tab);
   execute format('create index on public.%I (owner_id)',tab);
 end loop;
end $$;
revoke insert, update, delete on public.record_revisions,public.ai_jobs from authenticated;
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
values ('trace-private','trace-private',false,10485760,
 array['image/jpeg','image/png','audio/wav','audio/mpeg','application/pdf','text/plain']);
create policy trace_files on storage.objects for all to authenticated
 using(bucket_id='trace-private' and (storage.foldername(name))[1]=(select auth.uid()::text))
 with check(bucket_id='trace-private' and (storage.foldername(name))[1]=(select auth.uid()::text));
commit;
