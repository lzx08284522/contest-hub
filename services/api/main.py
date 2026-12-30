"""Trace API. Loopback development server, separate from the legacy Flask site."""
import hashlib
import json
import os
import time
from collections import defaultdict, deque
from datetime import datetime
from export import TAIPEI_TZ
from pathlib import Path
from threading import Lock
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.exceptions import HTTPException as HTTPError

from . import models as m, store

bearer = HTTPBearer(auto_error=False)


def create_app(folder=None, *, generation_service=False):
    root = Path(folder or store.ROOT / ".trace-private")
    backend = os.getenv("TRACE_AUTH", "local")
    if backend not in ("local", "supabase"):
        raise RuntimeError("Invalid TRACE_AUTH")
    if backend == "supabase":
        required = ("SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "TRACE_DB_URL")
        missing = [name for name in required if not os.getenv(name)]
        if missing:
            raise RuntimeError("Missing required cloud settings: " + ", ".join(missing))
    dbpath = root / (backend + ".sqlite")
    store.initialize(dbpath)
    digest=hashlib.sha256()
    for file in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(file.read_bytes())
    backend_build=digest.hexdigest()[:16]
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def lifespan(app):
        if generation_service:
            with worker.service():
                yield
        else:
            yield

    api = FastAPI(title="Trace. 學習歷程", version="1.0.0", lifespan=lifespan)
    v1 = APIRouter(prefix="/api/v1")
    counters, lock = defaultdict(deque), Lock()
    if backend == "supabase":
        base = os.environ["SUPABASE_URL"].rstrip("/") + "/auth/v1/"
        public_key = os.environ["SUPABASE_PUBLISHABLE_KEY"]
        if not base.startswith("https://") or not public_key.startswith("sb_publishable_"):
            raise RuntimeError("Expected Supabase HTTPS and publishable key")

    def error(status, message):
        return JSONResponse({"error":{"status":status,"message":message}},status_code=status)

    @api.exception_handler(HTTPError)
    async def handle_http(request,exc):
        return error(exc.status_code,exc.detail)

    @api.exception_handler(RequestValidationError)
    async def handle_input(request,exc):
        return error(422,"請確認欄位、資料格式與長度")

    @api.middleware("http")
    async def limit(request:Request,call_next):
        route = request.url.path
        if not route.startswith("/api/v1/"):
            result = await call_next(request)
            result.headers["Cache-Control"]="private, no-store"
            result.headers["X-Content-Type-Options"]="nosniff"
            return result
        restricted = route.startswith("/api/v1/account/") or route in {"/api/v1/auth/login","/api/v1/auth/register","/api/v1/exports","/api/v1/studio/pdf","/api/v1/studio/docx"}
        bucket = "export" if route.startswith(("/api/v1/exports","/api/v1/studio/")) else ("auth" if restricted else "api")
        key = (request.client.host if request.client else "",bucket)
        now = time.monotonic()
        with lock:
            q = counters[key]
            while q and now-q[0]>60:
                q.popleft()
            if len(q)>=(20 if restricted else 240):
                return error(429,"請稍後再試")
            q.append(now)
        if int(request.headers.get("content-length") or 0)>(116 if route=="/api/v1/account/restore" else 11)*1024*1024:
            return error(413,"上傳超出限制")
        result = await call_next(request)
        result.headers["Cache-Control"]="private, no-store"
        result.headers["X-Content-Type-Options"]="nosniff"
        return result

    def remote(method,action,token=None,body=None):
        headers={"apikey":public_key}
        if token:
            headers["Authorization"]="Bearer "+token
        try:
            r=httpx.request(method,base+action,headers=headers,json=body,timeout=10)
            if r.status_code>=500:
                raise HTTPException(503,"身分服務暫時無法使用")
            if not 200<=r.status_code<300:
                # Preserve the upstream status class and a short, redacted
                # message so Auth failures can be diagnosed without exposing
                # tokens or response headers.
                detail = r.text[:240].replace('\\n', ' ')
                status = 401 if r.status_code in (400, 401, 403) else 502
                raise HTTPException(status, f"Supabase Auth {r.status_code}: {detail}")
            return r.json() if r.content else {}
        except (httpx.HTTPError,ValueError):
            raise HTTPException(503,"身分服務無法連線") from None

    def authenticate(data,register):
        email,password=data.email.lower(),data.password.get_secret_value()
        if backend=="supabase":
            result=remote("POST","signup" if register else "token?grant_type=password",
                          body={"email":email,"password":password})
            if not result.get("access_token"):
                return {"confirmation_required":True}
            return {k:result[k] for k in ("access_token","expires_in","token_type")}
        with store.connection(dbpath) as db:
            return store.local_auth(db,email,password,register)

    cookie_path = "/api/v1/auth/restore"

    def web_cookie(request):
        return f"trace_session_{request.url.port or 80}"

    def web_auth(data, register, request, response):
        result = authenticate(data, register)
        if backend == "local" and request.headers.get("x-trace-web") == "1":
            response.set_cookie(web_cookie(request), result["access_token"],
                                max_age=result["expires_in"], httponly=True,
                                secure=request.url.scheme=="https", samesite="strict", path=cookie_path)
        return result

    @v1.post("/auth/register",status_code=201)
    def register(data:m.Credentials, request:Request, response:Response):
        return web_auth(data, True, request, response)

    @v1.post("/auth/login")
    def login(data:m.Credentials, request:Request, response:Response):
        return web_auth(data, False, request, response)

    @v1.post("/auth/restore")
    def restore(request:Request, response:Response):
        if backend != "local" or request.headers.get("x-trace-web") != "1":
            return {}
        token = request.cookies.get(web_cookie(request))
        if not token:
            return {}
        with store.connection(dbpath) as db:
            valid = db.execute("SELECT 1 FROM sessions WHERE hash=? AND expires>?",
                               (store.fingerprint(token),time.time())).fetchone()
        if not valid:
            response.delete_cookie(web_cookie(request), path=cookie_path)
            return {"expired":True}
        return {"access_token":token}

    def identity(auth:HTTPAuthorizationCredentials=Depends(bearer)):
        if not auth:
            raise HTTPException(401,"請先登入")
        with store.connection(dbpath) as db:
            if backend=="supabase":
                uid=str(UUID(remote("GET","user",auth.credentials)["id"]))
                db.execute("INSERT OR IGNORE INTO users(id) VALUES(?)",(uid,))
                return uid
            row=db.execute("SELECT owner FROM sessions WHERE hash=? AND expires>?",
                           (store.fingerprint(auth.credentials),time.time())).fetchone()
            if not row:
                raise HTTPException(401,"請重新登入")
            return row[0]

    @v1.post("/auth/logout",status_code=204)
    def logout(request:Request,user=Depends(identity),auth=Depends(bearer)):
        if backend=="supabase":
            remote("POST","logout?scope=local",auth.credentials)
        else:
            with store.connection(dbpath) as db:
                db.execute("DELETE FROM sessions WHERE hash=?",(store.fingerprint(auth.credentials),))
        response = Response(status_code=204)
        response.delete_cookie(web_cookie(request), path=cookie_path)
        return response

    @v1.get("/health")
    def health():
        with store.connection(dbpath) as db:
            db.execute("SELECT 1 FROM users LIMIT 1")
        storage_mode = "supabase" if backend == "supabase" else "local"
        return {"service":"Trace.","backend_build":backend_build,"auth":backend,"storage":storage_mode,"opportunities":len(m.catalog())}

    @v1.get("/profile")
    def profile(user=Depends(identity)):
        with store.connection(dbpath) as db:
            return (store.listing(db,user,"profile") or [m.Profile().model_dump()])[0]

    @v1.put("/profile")
    def update_profile(data:m.Profile,user=Depends(identity)):
        with store.connection(dbpath) as db:
            return store.save(db,user,"profile",user,data.model_dump())

    @v1.get("/opportunities")
    def opportunities(kind:str="",q:str="",level:str="",category:str="",upcoming:bool=False):
        today=datetime.now(TAIPEI_TZ).date().isoformat()
        return [r for r in m.catalog() if (not q or q.casefold() in " ".join(
            r.get(k) or "" for k in ("title","organizer","summary","category")).casefold())
            and (not kind or kind==r["kind"])
            and (not level or level in r.get("levels",[]))
            and (not category or category==r.get("category"))
            and (not upcoming or (r.get("deadline") or "")>=today)]

    def resource(kind,model):
        path="/"+kind
        def write(data,owner,key=None):
            doc=data.model_dump(mode="json")
            if doc.get("opportunity_id") and not any(r["id"]==doc["opportunity_id"] for r in m.catalog()):
                raise HTTPException(404,"找不到活動")
            with store.connection(dbpath) as db:
                return store.save(db,owner,kind,str(key or uuid4()),doc,update=key is not None)

        @v1.get(path,name="list_"+kind)
        def index(user=Depends(identity)):
            with store.connection(dbpath) as db:
                rows=store.listing(db,user,kind)
            field={"records":"occurred_at","calendar":"starts_at"}.get(kind)
            if field:
                rows.sort(key=lambda r:datetime.fromisoformat(r[field]),reverse=kind=="records")
            return rows

        @v1.post(path,status_code=201,name="create_"+kind)
        def create(data:model,user=Depends(identity)):
            return write(data,user)

        @v1.get(path+"/{key}",name="get_"+kind)
        def get(key:UUID,user=Depends(identity)):
            with store.connection(dbpath) as db:
                return dict(store.find(db,user,kind,str(key)),id=str(key))

        @v1.put(path+"/{key}",name="update_"+kind)
        def update(key:UUID,data:model,user=Depends(identity)):
            return write(data,user,key)

        @v1.delete(path+"/{key}",status_code=204,name="delete_"+kind)
        def delete(key:UUID,user=Depends(identity)):
            with store.connection(dbpath) as db:
                store.remove(db,user,kind,str(key))
            return Response(status_code=204)

    for name,model in (("projects",m.Project),("records",m.Record),("calendar",m.Event),
                       ("goals",m.Goal),("enrollments",m.Enrollment)):
        resource(name,model)

    @v1.get("/draft")
    def get_draft(user=Depends(identity)):
        with store.connection(dbpath) as db:
            rows=store.listing(db,user,"draft")
            return rows[0] if rows else None

    @v1.put("/draft")
    def draft(data:m.Record,user=Depends(identity)):
        with store.connection(dbpath) as db:
            return store.save(db,user,"draft",user,dict(data.model_dump(mode="json"),draft=True))

    @v1.delete("/draft",status_code=204)
    def clear_draft(user=Depends(identity)):
        with store.connection(dbpath) as db:
            db.execute("DELETE FROM entries WHERE owner=? AND kind='draft'",(user,))
        return Response(status_code=204)

    @v1.get("/records/{key}/revisions")
    def history(key:UUID,user=Depends(identity)):
        with store.connection(dbpath) as db:
            store.find(db,user,"records",str(key))
            return [{"snapshot":json.loads(row[0]),"changed":row[1]} for row in db.execute(
                "SELECT doc,changed FROM revisions WHERE owner=? AND record_id=? ORDER BY changed DESC",
                (user,str(key)))]

    from .files import routes
    routes(v1,identity,dbpath,backend)
    from . import assistant
    assistant.routes(v1,identity,dbpath)
    from . import insights
    insights.routes(v1,identity,dbpath)
    from . import google_personal
    google_personal.routes(v1,identity,dbpath,backend)
    from . import providers
    worker=providers.routes(v1,identity,dbpath)
    api.state.generation=worker
    from . import studio
    studio.routes(api,v1,identity,dbpath)
    from . import account
    account.routes(v1,identity,dbpath,backend)
    api.include_router(v1)
    web = store.ROOT / "apps/mobile/build/web"
    if (web / "index.html").is_file():
        from fastapi.staticfiles import StaticFiles
        api.mount("/",StaticFiles(directory=web,html=True),name="trace_mobile")
    return api


app=create_app()
