"""Deterministic worker faults only. These tests do not measure real model quality."""
import time
from datetime import datetime, timezone
from email.utils import format_datetime
import threading
import httpx
from test_trace import clients,ROOT
from services.api import providers as ai,store
from services.api.generation import Worker,delay


def request(a,count=1):
    a.put(ROOT+"/privacy",json={"allow_local":True,"allow_cloud":True}).raise_for_status()
    ids=[a.post(ROOT+"/records",json=dict(title=f"測試{i}",raw_text="我練習程式設計",occurred_at="2026-12-19T10:00:00Z")).json()["id"] for i in range(count)]
    return dict(records=ids,provider="local",headings=["過程"],consent=True,attempts=1)


def result(settings,sources,*args,**kw):
    return settings[1],dict(paragraphs=[dict(source=i+1,section=1,quote="我練習程式設計",text="我練習程式設計") for i in range(len(sources))],
                             advice=[],questions=[],observations=[])


def wait(a,uid,state):
    for _ in range(100):
        j=a.get(ROOT+"/compose/"+uid).json()
        if j["state"]==state:return j
        time.sleep(.06)
    raise AssertionError(j["state"])


def error(code,seconds):
    r=httpx.Response(code,headers={"Retry-After":str(seconds)},request=httpx.Request("POST","http://localhost"))
    r.raise_for_status()


def test_retry():
    assert delay({},0,0)==2 and delay({},1,0)==4
    assert delay({"retry-after":"90"},0,0)==90
    assert delay({"retry-after":format_datetime(datetime.fromtimestamp(160,timezone.utc))},0,100)==60


def test_resume_parts(clients,monkeypatch):
    a,b=clients
    calls=[]
    def generate(*args,**kwargs):
        calls.append(len(args[1]))
        if len(calls)==2:raise ValueError("evidence")
        return result(*args,**kwargs)
    monkeypatch.setenv("TRACE_LOCAL_MODEL","local-test")
    monkeypatch.setattr(ai,"generate",generate)
    uid=a.post(ROOT+"/compose",json=request(a,5)).json()["id"]
    assert wait(a,uid,"failed")["completed"]==1
    assert b.get(ROOT+"/compose/"+uid).status_code==404
    assert b.post(ROOT+"/compose/"+uid+"/resume",json={"consent":True}).status_code==404
    assert a.post(ROOT+"/compose/"+uid+"/resume",json={}).status_code==403
    a.post(ROOT+"/compose/"+uid+"/resume",json={"consent":True}).raise_for_status()
    job=wait(a,uid,"pending")
    assert calls==[4,1,1] and job["output"]["paragraphs"][-1]["source"]==5
    a.post(ROOT+"/compose/"+uid+"/accept").raise_for_status()
    assert a.post(ROOT+"/compose/"+uid+"/accept").status_code==409


def test_cancel_and_restart(clients,monkeypatch,tmp_path):
    a,b=clients
    gate=threading.Event()
    def generate(*args,**kwargs):
        gate.wait(4)
        return result(*args,**kwargs)
    monkeypatch.setenv("TRACE_LOCAL_MODEL","local-test")
    monkeypatch.setattr(ai,"generate",generate)
    uid=a.post(ROOT+"/compose",json=request(a)).json()["id"]
    wait(a,uid,"running")
    assert b.post(ROOT+"/compose/"+uid+"/cancel").status_code==404
    a.post(ROOT+"/compose/"+uid+"/cancel").raise_for_status()
    gate.set()
    wait(a,uid,"cancelled")
    with store.connection(tmp_path/"local.sqlite") as db:
        db.execute("UPDATE entries SET doc=json_set(doc,'$.state','queued','$.run','other') WHERE id=?",(uid,))
    idle=Worker(tmp_path/"local.sqlite")
    assert a.get(ROOT+"/compose/"+uid).json()["state"]=="queued"
    import pytest
    with pytest.raises(RuntimeError):
        with idle.service():
            pytest.fail("another worker took over a live service")
    assert a.get(ROOT+"/compose/"+uid).json()["state"]=="queued"


def test_limited_retry(clients,monkeypatch):
    a,_=clients
    seen=[]
    def generate(settings,*args,**kwargs):
        seen.append(settings[1])
        error(429,1 if len(seen)==1 else 100)
    monkeypatch.setenv("TRACE_OPENROUTER_KEY","offline-fixture")
    monkeypatch.setattr(Worker,"available",lambda self: self.catalog)
    a.app.state.generation.catalog={ai.free_model():False}
    a.app.state.generation.checked=time.time()
    monkeypatch.setattr(ai,"generate",generate)
    data=request(a)|dict(provider="free",attempts=2)
    uid=a.post(ROOT+"/compose",json=data).json()["id"]
    assert wait(a,uid,"failed")["attempts"]==2
    assert len(set(seen))==2 and seen[-1]=="openrouter/free"
    assert a.get(ROOT+"/providers").json()["free"]["remaining"]==6
    assert a.post(ROOT+"/compose/"+uid+"/resume",json={"consent":True}).status_code==429

