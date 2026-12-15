"""Local, user-initiated one-way sync. No shared service account or persisted OAuth token."""
from datetime import datetime, timedelta
from hashlib import sha256
import os
import secrets
from threading import Lock
import time
from urllib.parse import quote, urlencode

from fastapi import Depends, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
import httpx
from export import TAIPEI_TZ
from . import store

SCOPE = "https://www.googleapis.com/auth/calendar.app.created"
CALLBACK = "/api/v1/google/callback"
ORIGIN = "http://127.0.0.1:8000"
CALENDARS = "https://www.googleapis.com/calendar/v3/calendars"


def event_payload(row):
    start = datetime.fromisoformat(row["starts_at"]).astimezone(TAIPEI_TZ)
    payload = {"id":row["id"].replace("-",""), "summary":row["title"]}
    if row["kind"]=="deadline":
        payload.update(start={"date":start.date().isoformat()},
                       end={"date":(start.date()+timedelta(days=1)).isoformat()},
                       reminders={"useDefault":False,"overrides":[] if row["status"]=="done" else [
                           {"method":"popup","minutes":1440}]})
    else:
        payload.update(start={"dateTime":start.isoformat()}, end={"dateTime":(start+timedelta(minutes=1)).isoformat()}, endTimeUnspecified=True)
    return payload


def result(message):
    return HTMLResponse('<!doctype html><html lang="zh-Hant"><meta charset="utf-8">'
                        '<meta name="viewport" content="width=device-width,initial-scale=1">'
                        '<title>Trace. 日曆</title><h1>Trace.</h1><p>'+message+
                        '</p><a href="/">回到 Trace.</a></html>',
                        headers={"Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'none'"})


def routes(router,identity,path,backend):
    pending = {}
    lock = Lock()
    client_id = os.getenv("TRACE_GOOGLE_CLIENT_ID")
    secret = os.getenv("TRACE_GOOGLE_CLIENT_SECRET")

    @router.post("/google/start")
    def start(request:Request,response:Response,user=Depends(identity)):
        if not client_id or not secret or backend!="local":
            raise HTTPException(503,"尚未設定個人 Google OAuth，請先使用 ICS 匯出。")
        if request.headers.get("origin")!=ORIGIN or request.headers.get("x-trace-web")!="1":
            raise HTTPException(403,"請從本機 Trace. 網頁啟動授權")
        with store.connection(path) as db:
            rows=store.listing(db,user,"calendar")
        if not rows:
            raise HTTPException(422,"日曆中尚無事件")
        state,nonce=secrets.token_urlsafe(32),secrets.token_urlsafe(32)
        fingerprint=store.fingerprint(request.headers["authorization"].split()[-1])
        with lock:
            now=time.monotonic()
            for k in [k for k,v in pending.items() if v[0]<=now or v[1]==user]:
                del pending[k]
            pending[state]=(now+300,user,nonce,fingerprint,rows)
        response.set_cookie("trace_oauth",nonce,max_age=300,path=CALLBACK,httponly=True,samesite="lax")
        return {"url":"https://accounts.google.com/o/oauth2/v2/auth?"+urlencode({
            "client_id":client_id,"redirect_uri":ORIGIN+CALLBACK,"response_type":"code",
            "scope":"openid "+SCOPE,"state":state,"prompt":"select_account consent",
            "access_type":"online"})}

    @router.get("/google/callback")
    def callback(request:Request,state:str="",code:str=""):
        with lock:
            saved=pending.pop(state,None)
        if not saved or not code or time.monotonic()>saved[0] or request.cookies.get("trace_oauth")!=saved[2]:
            return result("授權取消、無效或已過期，未同步。")
        _,user,_,fingerprint,rows=saved
        with store.connection(path) as db:
            if not db.execute("SELECT 1 FROM sessions WHERE owner=? AND hash=? AND expires>?",
                              (user,fingerprint,time.time())).fetchone() or rows!=store.listing(db,user,"calendar"):
                return result("登入狀態或日曆已變更，請重新確認。")
            previous=store.listing(db,user,"google_calendar")
        synced=0
        try:
            with httpx.Client(timeout=12,trust_env=False) as client:
                auth=client.post("https://oauth2.googleapis.com/token",data={
                    "code":code,"client_id":client_id,"client_secret":secret,
                    "grant_type":"authorization_code","redirect_uri":ORIGIN+CALLBACK}).raise_for_status().json()
                if SCOPE not in auth.get("scope","").split():
                    return result("沒有專用日曆權限。")
                client.headers["Authorization"]="Bearer "+auth["access_token"]
                sub=client.get("https://openidconnect.googleapis.com/v1/userinfo").raise_for_status().json()["sub"]
                account=sha256(sub.encode()).hexdigest()
                if previous:
                    if account!=previous[0]["account"]:
                        return result("Google 帳號與首次授權不同，已停止同步。")
                    calendar=previous[0]["calendar"]
                else:
                    calendar=client.post(CALENDARS,json={"summary":"Trace. 個人日曆","timeZone":"Asia/Taipei"}).raise_for_status().json()["id"]
                    with store.connection(path) as db:
                        store.save(db,user,"google_calendar",user,dict(calendar=calendar,account=account))
                if not calendar.endswith("@group.calendar.google.com"):
                    return result("未辨識為專用日曆，已停止同步。")
                url=CALENDARS+"/"+quote(calendar,safe="")+"/events"
                for row in rows:
                    item=event_payload(row)
                    res=client.post(url,json=item)
                    if res.status_code==409:
                        uid=item.pop("id")
                        res=client.put(url+"/"+uid,json=item)
                    res.raise_for_status()
                    synced+=1
        except (httpx.HTTPError,ValueError,KeyError):
            return result(f"已完成 {synced} 筆，連線或授權異常。可重新授權續傳。")
        return result(f"已同步 {synced} 筆到 Trace. 專用日曆。")

