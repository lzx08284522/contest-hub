"""Single-process local worker. Persist checkpoints, never queue credentials."""
import hashlib
import json
import queue
import threading
import os
import sqlite3
from contextlib import contextmanager
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from uuid import UUID, uuid4

import httpx
from fastapi import Depends, HTTPException

from . import providers as ai, store

ACTIVE={"queued","running","waiting"}
RESUMABLE={"failed","interrupted","cancelled"}
FIELDS=("動機","目標","背景知識","技術原理","實作過程","問題","原因","解法","個人貢獻","團隊合作","成果","反思","能力成長","未來改進")
KEYS=("motivation","objective","背景","原理","raw_text","problem","原因","solution","contribution","隊友","outcome","reflection","學會","下次")


def delay(headers,n,now):
    value=headers.get("retry-after")
    seconds=0
    if value:
        try:
            seconds=int(value)
        except ValueError:
            try:
                seconds=parsedate_to_datetime(value).timestamp()-now
            except (TypeError,ValueError,OverflowError):
                pass
    return max(2**(n+1),seconds)


def catalog_models(items):
    return {row["id"]:("image" in row["architecture"]["input_modalities"])
            for row in items
            if row["id"].endswith(":free") and "response_format" in row["supported_parameters"]
            and all(float(row["pricing"].get(k) or 0)==0 for k in ("prompt","completion","image","request"))}


def candidates(provider,vision):
    cfg=ai.config(provider,vision)
    if not cfg:
        return []
    if provider=="local":
        return [cfg[1]]
    fallback="google/gemma-4-31b-it:free" if vision else "openrouter/free"
    if fallback==cfg[1]:
        fallback="google/gemma-4-26b-a4b-it:free" if vision else "z-ai/glm-5.3:free"
    return list(dict.fromkeys([cfg[1],fallback]+(["google/gemma-4-26b-a4b-it:free"] if vision else [])))


def chunks(sources,vision):
    official=sources[-1].startswith("官方條件（非個人成果）")
    groups=[]
    group=[]
    for index,source in enumerate(sources):
        if official and index==len(sources)-1:
            break
        if group and (len(group)>=4 or sum(len(sources[j]) for j in group)+len(source)>6000):
            groups.append(group)
            group=[]
        group.append(index)
    if group:
        groups.append(group)
    if official:
        for part in groups:
            part.append(len(sources)-1)
    return groups


def aggregate(parts):
    result={k:[] for k in ("paragraphs","questions","observations","advice")}
    for part in parts:
        for k in result:
            for item in part["output"][k]:
                if isinstance(item,dict):
                    item=dict(item,source=part["indices"][item["source"]-1]+1)
                if item not in result[k]:
                    result[k].append(item)
    return result


def authorize(db,user,data):
    if not data.consent:
        raise HTTPException(403,"本次傳送需要明確同意")
    if not ai.config(data.provider):
        raise HTTPException(503,"模型尚未設定，可以繼續手動編輯。")
    prefs=store.listing(db,user,"privacy")
    flag="allow_cloud" if data.provider=="free" else "allow_local"
    if not prefs or not prefs[0].get(flag):
        raise HTTPException(403,"請先在隱私設定允許所選服務")
    return ai.collect(db,user,data)


def fingerprints(images):
    return [hashlib.sha256(image).hexdigest() for image in images]


def public(uid,job):
    return dict(id=uid,state=job["state"],completed=len(job["parts"]),total=len(job["groups"]),
                model=job["model"],provider=job["provider"],message=job.get("message",""),
                attempts=job.get("attempts",0),retry_at=job.get("retry_at",0),
                records=job["input"]["records"],evidence=job["input"]["evidence"],headings=job["input"]["headings"],missing=job["missing"],
                output=job.get("output") or aggregate(job["parts"]),
                activities=ai.activity_links(job.get("output",{}).get("advice",[])))


def cooldown(db,model):
    return db.execute("SELECT coalesce(max(retry_at),0) FROM model_attempts WHERE model=?",(model,)).fetchone()[0]


class Worker:
    def __init__(self,path):
        self.path=path
        self.tasks=queue.Queue(maxsize=32)
        self.lock=threading.Lock()
        self.thread=None
        self.checked=0
        self.catalog=None
        self.unavailable=set()
        self.catalog_lock=threading.Lock()
        self.pid=None
        self.stopping=threading.Event()

    def owns(self):
        return self.pid==os.getpid() and not self.stopping.is_set()

    def require_owner(self):
        if not self.owns():
            raise HTTPException(503,"此程序未取得生成服務執行權")

    @contextmanager
    def service(self):
        if self.stopping.is_set():
            raise RuntimeError("Create a new worker for each service lifetime")
        # A separate SQLite lock survives across transactions on the data DB.
        # The OS releases it on process exit, including abnormal termination.
        lease=sqlite3.connect(str(self.path.resolve())+".worker-lock",timeout=0)
        try:
            try:
                lease.execute("BEGIN EXCLUSIVE")
            except sqlite3.OperationalError as exc:
                raise RuntimeError("Generation worker already running or unavailable") from exc
            self.pid=os.getpid()
            try:
                self.recover()
                yield
            finally:
                self.stopping.set()
                self.pid=None
                if self.thread and self.thread.is_alive():
                    self.thread.join(timeout=2)
        finally:
            lease.close()

    def available(self):
        with self.catalog_lock:
            if time.time()-self.checked>900:
                try:
                    r=httpx.get("https://openrouter.ai/api/v1/models",timeout=6,trust_env=False)
                    r.raise_for_status()
                    catalog=catalog_models(r.json()["data"])
                    blocked=set()
                    for name in set(candidates("free",False)+candidates("free",True)):
                        if name not in catalog:
                            continue
                        response=httpx.get("https://openrouter.ai/api/v1/models/"+name+"/endpoints",timeout=5,trust_env=False)
                        if response.status_code==404 or (response.is_success and not any(
                                e.get("status")==0 for e in response.json()["data"]["endpoints"])):
                            blocked.add(name)
                    self.unavailable=blocked
                    self.catalog={k:v for k,v in catalog.items() if k not in blocked}
                except (httpx.HTTPError,KeyError,ValueError,TypeError):
                    self.catalog=None
                self.checked=time.time()
            return self.catalog

    def recover(self):
        self.require_owner()
        with store.connection(self.path) as db:
            db.execute("UPDATE model_attempts SET outcome='interrupted' WHERE outcome='running'")
            db.execute("""UPDATE entries SET doc=json_set(doc,'$.state','interrupted','$.message','服務曾中斷，請確認後續跑')
                WHERE kind='ai_jobs' AND json_extract(doc,'$.parts') IS NOT NULL
                AND json_extract(doc,'$.state') IN ('queued','running','waiting')""")

    def enqueue(self,user,key,run):
        self.require_owner()
        with self.lock:
            self.tasks.put_nowait((user,key,run))
            if not self.thread or not self.thread.is_alive():
                self.thread=threading.Thread(target=self.loop,daemon=True)
                self.thread.start()

    def loop(self):
        while self.owns():
            try:
                user,key,run=self.tasks.get(timeout=.3)
            except queue.Empty:
                continue
            try:
                self.execute(user,key,run)
            except Exception:
                if not self.owns():
                    continue
                with store.connection(self.path) as db:
                    db.execute("BEGIN IMMEDIATE")
                    try:
                        job=store.find(db,user,"ai_jobs",key)
                    except HTTPException:
                        continue
                    if job.get("run")==run and job["state"] in ACTIVE:
                        job.update(state="failed",message="來源、授權或模型處理失敗，請檢查後再試")
                        store.save(db,user,"ai_jobs",key,job,True)
            finally:
                self.tasks.task_done()

    def execute(self,user,key,run):
        def stopped():
            if not self.owns():
                return True
            with store.connection(self.path) as db:
                try:
                    item=store.find(db,user,"ai_jobs",key)
                except HTTPException:
                    return True
            return item.get("run")!=run or item["state"] not in ACTIVE

        n=0
        with store.connection(self.path) as db:
            initial=store.find(db,user,"ai_jobs",key)
            cloud=initial["provider"]=="free"
        while self.owns():
            if cloud:
                if stopped():
                    return
                with store.connection(self.path) as db:
                    exhausted=ai.usage(db,"free")>=ai.LIMIT
                if not exhausted:
                    self.available()
            with store.connection(self.path) as db:
                db.execute("BEGIN IMMEDIATE")
                job=store.find(db,user,"ai_jobs",key)
                if job["run"]!=run or job["state"] not in ("queued","waiting"):
                    return
                data=ai.Request.model_validate(job["input"])
                sources,images=authorize(db,user,data)
                if sources!=job["sources"] or fingerprints(images)!=job["images"]:
                    raise ValueError("source changed")
                idx=len(job["parts"])
                part=job["groups"][idx]
                pictures=images if idx==0 else []
                url,_,secret=ai.config(data.provider,bool(pictures))
                models=candidates(data.provider,bool(pictures))
                now=time.time()
                if data.provider=="free" and self.catalog is None:
                    models=[]
                if data.provider=="free" and self.catalog is not None and now-self.checked<900:
                    models=[m for m in models if m=="openrouter/free" or
                            (m in self.catalog and (not pictures or self.catalog[m]))]
                available=[m for m in models if cooldown(db,m)<=now]
                exhausted=ai.usage(db,data.provider)>=ai.LIMIT
                if exhausted or not available:
                    job.update(state="failed",message="沒有可用路由或模型冷卻中" if not exhausted else "本機今日呼叫上限已達")
                    store.save(db,user,"ai_jobs",key,job,True)
                    return
                model=available[-1] if n else available[0]
                attempt=db.execute("INSERT INTO model_attempts(provider,model,day,started,outcome) VALUES(?,?,?,?,?)",
                    (data.provider,model,datetime.now(ai.TAIPEI_TZ).date().isoformat(),now,"running")).lastrowid
                job.update(model=model,state="running",attempts=job["attempts"]+1,message="生成與核對引文",retry_at=0)
                store.save(db,user,"ai_jobs",key,job,True)
            status="ok"
            wait=0
            retry=False
            try:
                if stopped():
                    return
                actual,output=ai.generate((url,model,secret),[sources[i] for i in part],pictures,data.headings,
                                          question=data.question,cancelled=stopped)
            except Exception as exc:
                code=exc.response.status_code if isinstance(exc,httpx.HTTPStatusError) else None
                status=str(code) if code else type(exc).__name__
                retry=code in (404,408,429,500,502,503,504) or isinstance(exc,(TimeoutError,httpx.TransportError,ai.IncompleteGeneration,json.JSONDecodeError))
                wait=delay(exc.response.headers if code else {},n,time.time()) if retry else 0
                if code==404 and cloud:
                    with self.catalog_lock:
                        self.checked=0
                message={401:"模型憑證無效",402:"免費服務不可用",403:"模型拒絕存取",404:"無相容的免費路由",429:"供應商限流"}.get(
                    code,"模型輸出不完整或連線中斷" if retry else "來源或結構驗證未通過")
            with store.connection(self.path) as db:
                db.execute("BEGIN IMMEDIATE")
                if not self.owns():
                    return
                db.execute("UPDATE model_attempts SET outcome=?,retry_at=? WHERE id=? AND outcome='running'",(status,time.time()+(max(900,wait) if status=="404" else wait),attempt))
                if stopped():
                    return
                if status=="ok":
                    job["parts"].append(dict(model=actual,indices=part,output=output))
                    job.update(model=actual,state="queued",message="分段已儲存")
                    n=0
                    if len(job["parts"])==len(job["groups"]):
                        job.update(state="pending",message="請逐段核對",output=aggregate(job["parts"]))
                else:
                    n+=1
                    retry=retry and n<data.attempts and wait<=30 and ai.usage(db,data.provider)<ai.LIMIT
                    job.update(state="waiting" if retry else "failed",message=message,retry_at=time.time()+wait)
                store.save(db,user,"ai_jobs",key,job,True)
            if job["state"] not in ACTIVE:
                return
            if wait:
                until=time.monotonic()+wait
                while time.monotonic()<until:
                    if stopped():
                        return
                    time.sleep(.25)


def install(router,identity,path):
    worker=Worker(path)


    def dispatch(user,key,job):
        try:
            worker.enqueue(user,key,job["run"])
        except queue.Full:
            with store.connection(path) as db:
                job.update(state="failed",message="佇列已滿")
                store.save(db,user,"ai_jobs",key,job,True)
        return public(key,job)

    @router.post("/compose",status_code=202)
    def compose(data:ai.Request,user=Depends(identity)):
        worker.require_owner()
        with store.connection(path) as db:
            db.execute("BEGIN IMMEDIATE")
            sources,images=authorize(db,user,data)
            if ai.usage(db,data.provider)>=ai.LIMIT:
                raise HTTPException(429,"本機今日呼叫上限已達")
            if any(j.get("parts") is not None and j["state"] in ACTIVE for j in store.listing(db,user,"ai_jobs")):
                raise HTTPException(409,"已有生成任務，請先查看進度或取消")
            key=str(uuid4())
            job=dict(state="queued",run=str(uuid4()),provider=data.provider,model=ai.config(data.provider,bool(images))[1],
                     input=data.model_dump(mode="json"),sources=sources,images=fingerprints(images),
                     groups=chunks(sources,images),parts=[],attempts=0,
                     missing=[label for label,k in zip(FIELDS,KEYS) if not any(k in s for s in sources[:len(data.records)])])
            store.save(db,user,"ai_jobs",key,job)
        return dispatch(user,key,job)

    @router.get("/compose")
    def jobs(user=Depends(identity)):
        with store.connection(path) as db:
            return [public(j["id"],j) for j in store.listing(db,user,"ai_jobs")
                    if "parts" in j and j["state"]!="accepted"][:12]

    @router.get("/compose/{uid}")
    def detail(uid:UUID,user=Depends(identity)):
        with store.connection(path) as db:
            job=store.find(db,user,"ai_jobs",str(uid))
            if "parts" not in job:
                raise HTTPException(404,"找不到任務")
            return public(str(uid),job)

    @router.post("/compose/{uid}/cancel")
    def cancel(uid:UUID,user=Depends(identity)):
        worker.require_owner()
        with store.connection(path) as db:
            db.execute("BEGIN IMMEDIATE")
            job=store.find(db,user,"ai_jobs",str(uid))
            if "parts" not in job or job["state"] not in ACTIVE:
                raise HTTPException(409,"此任務已停止")
            job.update(state="cancelled",message="已取消後續處理，已送出請求仍計入額度")
            store.save(db,user,"ai_jobs",str(uid),job,True)
            return public(str(uid),job)

    @router.post("/compose/{uid}/resume",status_code=202)
    def resume(uid:UUID,body:dict,user=Depends(identity)):
        worker.require_owner()
        if body.get("consent") is not True:
            raise HTTPException(403,"請重新同意傳送")
        with store.connection(path) as db:
            db.execute("BEGIN IMMEDIATE")
            job=store.find(db,user,"ai_jobs",str(uid))
            if "parts" not in job or job["state"] not in RESUMABLE:
                raise HTTPException(409,"此任務無法續跑")
            data=ai.Request.model_validate(job["input"])
            sources,images=authorize(db,user,data)
            if sources!=job["sources"] or fingerprints(images)!=job["images"]:
                raise HTTPException(409,"來源已改變，請建立新任務")
            if ai.usage(db,data.provider)>=ai.LIMIT or job.get("retry_at",0)>time.time():
                raise HTTPException(429,"尚在冷卻或已達上限")
            if any(j.get("parts") is not None and j["state"] in ACTIVE for j in store.listing(db,user,"ai_jobs")):
                raise HTTPException(409,"已有生成任務，請先查看進度或取消")
            job.update(state="queued",run=str(uuid4()),message="繼續處理")
            store.save(db,user,"ai_jobs",str(uid),job,True)
        return dispatch(user,str(uid),job)

    @router.post("/model-health/refresh")
    def refresh(user=Depends(identity)):
        with store.connection(path) as db:
            if ai.usage(db,"free")>=ai.LIMIT:
                raise HTTPException(429,"本機今日呼叫上限已達")
        models=worker.available()
        if not models:
            raise HTTPException(503,"模型目錄暫時無法讀取")
        return {"text":sorted(models),"vision":sorted(k for k,v in models.items() if v)}

    @router.get("/model-health")
    def health(user=Depends(identity)):
        with store.connection(path) as db:
            result=[]
            for vision in (False,True):
                for model in candidates("free",vision):
                    last=db.execute("SELECT outcome FROM model_attempts WHERE model=? ORDER BY id DESC LIMIT 1",(model,)).fetchone()
                    result.append(dict(vision=vision,model=model,status="unavailable" if model in worker.unavailable else (last[0] if last else "unknown"),retry_at=cooldown(db,model)))
            return result


    return worker
