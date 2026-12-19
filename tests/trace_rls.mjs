// npm install --prefix .ai_cache/pg @electric-sql/pglite
import {createRequire} from 'node:module'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const {PGlite}=createRequire(new URL('../.ai_cache/pg/package.json',import.meta.url))('@electric-sql/pglite')
const db=new PGlite()
const a='11111111-1111-4111-8111-111111111111', b='22222222-2222-4222-8222-222222222222'
try {
 await db.exec(`
 create role anon; create role authenticated;
 create schema auth; create schema storage;
 create table auth.users(id uuid primary key);
 insert into auth.users values ('${a}'), ('${b}');
 create function auth.uid() returns uuid language sql as $$select current_setting('test.uid')::uuid$$;
 create table storage.buckets(id text,name text,public bool,file_size_limit int,allowed_mime_types text[]);
 create table storage.objects(bucket_id text, name text);
 alter table storage.objects enable row level security;
 create function storage.foldername(text) returns text[] language sql as $$select string_to_array($1,'/')$$;
 grant usage on schema auth,storage to authenticated;
 grant select,insert on storage.objects to authenticated;`)
 await db.exec(readFileSync('database/migrations/001_trace.sql','utf8').replace(/^\uFEFF/,''))
 await db.exec(readFileSync('database/migrations/002_studio.sql','utf8').replace(/^\uFEFF/,''))
 assert.ok((await db.query("select allowed_mime_types from storage.buckets where id='trace-private'")).rows[0].allowed_mime_types.some(x=>x.endsWith('wordprocessingml.document')))
 await db.exec(`set role authenticated; set test.uid='${a}';
 insert into studio_drafts(owner_id,revision,content) values ('${a}',1,'{}');
 insert into projects(id,owner_id,title) values ('${a}','${a}','project A');
 insert into storage.objects values ('trace-private','${a}/photo.jpg');`)
 assert.equal((await db.query('select * from projects')).rows.length,1)
 await db.exec(`set test.uid='${b}'`)
 for(const name of ['projects','storage.objects','studio_drafts']) assert.equal((await db.query('select * from '+name)).rows.length,0)
 await assert.rejects(db.exec(`insert into studio_drafts(owner_id,revision,content) values ('${a}',1,'{}')`),{code:'42501'})
 await assert.rejects(db.exec(`insert into projects(owner_id,title) values ('${a}','spoof')`),{code:'42501'})
 await assert.rejects(db.exec(`insert into records(owner_id,project_id,title,occurred_at) values ('${b}','${a}','cross',now())`),{code:'23503'})
 await assert.rejects(db.exec(`insert into storage.objects values ('trace-private','${a}/spoof')`),{code:'42501'})
 console.log('PostgreSQL migration, RLS and cross-owner constraints passed (local PGlite)')
} catch(e){console.error(e.message,e.code); process.exitCode=1} finally{await db.close()}
