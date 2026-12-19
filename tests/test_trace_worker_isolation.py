"""Independent processes and a localhost HTTP fixture. No cloud inference."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import subprocess
import sys
import threading
import time

import pytest
from fastapi.testclient import TestClient
from services.api import providers as ai, store
from services.api.generation import Worker
from services.api.main import create_app
from test_trace import clients, ROOT
from test_trace_queue import request, result, wait, error


def child(folder,script):
    prelude="""from pathlib import Path
import sys,os
from services.api.main import create_app
from services.api import store
from fastapi.testclient import TestClient
folder=Path(sys.argv[1])
"""
    p=subprocess.run([sys.executable,"-c",prelude+script,str(folder)],timeout=45,capture_output=True)
    assert p.returncode==0,p.stderr[-400:]


def test_process_boundary_and_restart(tmp_path,monkeypatch):
    monkeypatch.setenv("TRACE_AUTH","local")
    path=tmp_path/"local.sqlite"
    child(tmp_path,"""
app=create_app(folder,generation_service=True)
with TestClient(app):
    with store.connection(folder/"local.sqlite") as db:
        db.execute("INSERT INTO users(id) VALUES ('qa')")
        store.save(db,"qa","ai_jobs","job",dict(state="running",run="old",parts=[{"model":"fixture"}]))
        db.execute("INSERT INTO model_attempts(provider,model,day,started,outcome) VALUES('local','fixture','2000-01-01',0,'running')")
    os._exit(0)
""")
    def read():
        with store.connection(path) as db:
            return store.find(db,"qa","ai_jobs","job"),db.execute("select outcome from model_attempts").fetchone()[0]
    child(tmp_path,"with TestClient(create_app(folder)): pass")
    assert read()[0]["state"]=="running" and read()[1]=="running"
    with TestClient(create_app(tmp_path,generation_service=True)):
        j,state=read()
        assert state==j["state"]=="interrupted" and j["parts"]==[dict(model="fixture")]
        with store.connection(path) as db:
            db.execute("UPDATE entries SET doc=json_set(doc,'$.state','running')")
        child(tmp_path,"""
try:
    with TestClient(create_app(folder,generation_service=True)):
        raise AssertionError("duplicate owner")
except RuntimeError as e:
    assert "already running" in str(e)
""")
        assert read()[0]["state"]=="running"
    with TestClient(create_app(tmp_path,generation_service=True)):
        assert read()[0]["state"]=="interrupted"


@contextmanager
def endpoint(monkeypatch):
    calls=[]
    class Server(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_POST(self):
            data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            sources=json.loads(data["messages"][1]["content"][0]["text"])["sources"]
            calls.append(sources)
            obj=result(("","test",""),sources)[1]
            content=json.dumps(obj,ensure_ascii=False) if len(calls)!=2 else '{"paragraphs":['
            body=json.dumps(dict(choices=[dict(message=dict(content=content))])).encode()
            self.send_response(200)
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    with ThreadingHTTPServer(("127.0.0.1",0),Server) as server:
        monkeypatch.setenv("TRACE_LOCAL_PORT",str(server.server_port))
        monkeypatch.setenv("TRACE_LOCAL_MODEL","offline")
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield calls
        finally:
            server.shutdown()
            thread.join(2)


def test_partial_json_http_checkpoint(clients,monkeypatch):
    a,_=clients
    with endpoint(monkeypatch) as calls:
        uid=a.post(ROOT+"/compose",json=request(a,5)).json()["id"]
        failed=wait(a,uid,"failed")
        assert failed["completed"]==1 and len(failed["output"]["paragraphs"])==4
        time.sleep(2.1)
        a.post(ROOT+"/compose/"+uid+"/resume",json={"consent":True}).raise_for_status()
        assert wait(a,uid,"pending")["completed"]==2
        assert list(map(len,calls))==[4,1,1]
        assert a.get(ROOT+"/providers").json()["local"]["remaining"]==5


@pytest.mark.parametrize("code",[404,429,408,0])
def test_errors_and_fallback(clients,monkeypatch,code):
    a,_=clients
    worker=a.app.state.generation
    seen=[]
    def offline_catalog(self):
        self.catalog={ai.free_model():False}
        self.checked=time.time()
        return self.catalog
    monkeypatch.setattr(Worker,"available",offline_catalog)
    monkeypatch.setenv("TRACE_OPENROUTER_KEY","offline-test-only")
    def generate(settings,*args,**kw):
        seen.append(settings[1])
        if len(seen)==1:
            if not code:
                raise TimeoutError()
            error(code,1)
        return result(settings,*args,**kw)
    monkeypatch.setattr(ai,"generate",generate)
    uid=a.post(ROOT+"/compose",json=request(a)|dict(provider="free",attempts=2)).json()["id"]
    job=wait(a,uid,"pending")
    assert job["attempts"]==2 and seen==[ai.free_model(),"openrouter/free"]
    if code==404:
        assert a.get(ROOT+"/model-health").json()[0]["retry_at"]>time.time()+850


def test_cancel_backoff_prevents_retry(clients,monkeypatch):
    a,_=clients
    calls=[]
    def generate(*args,**kw):
        calls.append(1)
        error(429,2)
    monkeypatch.setenv("TRACE_LOCAL_MODEL","offline")
    monkeypatch.setattr(ai,"generate",generate)
    uid=a.post(ROOT+"/compose",json=request(a,5)|dict(attempts=2)).json()["id"]
    wait(a,uid,"waiting")
    a.post(ROOT+"/compose/"+uid+"/cancel").raise_for_status()
    time.sleep(2.2)
    assert calls==[1] and wait(a,uid,"cancelled")["completed"]==0



def test_quota_stops_metadata_and_generation_between_parts(clients,monkeypatch):
    a,_=clients
    lookups=[]
    def catalog(self):
        lookups.append(1)
        self.catalog={ai.free_model():False}
        self.checked=time.time()
        return self.catalog
    monkeypatch.setattr(Worker,"available",catalog)
    monkeypatch.setenv("TRACE_OPENROUTER_KEY","offline-test-only")
    monkeypatch.setattr(ai,"LIMIT",1)
    monkeypatch.setattr(ai,"generate",result)
    uid=a.post(ROOT+"/compose",json=request(a,5)|dict(provider="free")).json()["id"]
    job=wait(a,uid,"failed")
    assert job["completed"]==job["attempts"]==1 and lookups==[1]
    assert "上限" in job["message"]
