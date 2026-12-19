import pytest
from fastapi.testclient import TestClient

from services.api.main import create_app

ROOT = "/api/v1"


@pytest.fixture
def clients(tmp_path, monkeypatch):
    monkeypatch.setenv("TRACE_AUTH","local")
    app = create_app(tmp_path)
    result = []
    for index in [1,2]:
        c = TestClient(app)
        data = dict(email=f"student{index}@example.invalid",password="trace-test-only-2026")
        assert c.post(ROOT+"/auth/register",json=data).status_code == 201
        login = c.post(ROOT+"/auth/login",json=data)
        assert login.status_code == 200
        c.headers["Authorization"] = "Bearer " + login.json()["access_token"]
        result.append(c)
    with app.state.generation.service():
        yield result


def test_trace_isolation(clients):
    a,b=clients
    assert TestClient(a.app).get(ROOT+"/records").status_code==401
    assert a.post(ROOT+"/projects",json={"title":"test","user_id":"B"}).status_code==422
    project=a.post(ROOT+"/projects",json={"title":"電路設計"}).json()
    path=ROOT+"/projects/"+project["id"]
    assert b.get(path).status_code==404
    assert b.put(path,json={"title":"B"}).status_code==404
    assert b.delete(path).status_code==404
    assert b.get(ROOT+"/projects").json()==[]
    payload=dict(title="電路",project_id=project["id"],occurred_at="2026-12-01T11:00:00+08:00",raw_text="原文")
    assert b.post(ROOT+"/records",json=payload).status_code==404
    record=a.post(ROOT+"/records",json=payload).json()
    rp=ROOT+"/records/"+record["id"]
    assert a.put(rp,json=dict(payload,raw_text="第二版")).status_code==200
    assert a.get(rp+"/revisions").json()[0]["snapshot"]["raw_text"]=="原文"
    assert b.get(rp+"/revisions").status_code==404
    assert a.delete(path).status_code==409
    assert a.delete(rp).status_code==204
    assert a.delete(path).status_code==204
    assert a.post(ROOT+"/auth/logout").status_code==204
    assert a.get(ROOT+"/profile").status_code==401


def test_profile_calendar_goals(clients):
    a,b=clients
    assert a.put(ROOT+"/profile",json=dict(grade="高二")).status_code==200
    assert b.get(ROOT+"/profile").json()["grade"]==""
    items=a.get(ROOT+"/opportunities",params=dict(q="智慧科技競賽",level="高職")).json()
    assert items and items[0]["deadline"]=="2027-03-11"
    for name,data in [
        ("calendar",dict(title="專題里程碑",starts_at="2026-12-20T00:00:00Z")),
        ("goals",dict(university="測試",department="資訊")),
        ("enrollments",dict(opportunity_id=items[0]["id"]))
    ]:
        route=ROOT+"/"+name
        assert a.post(route,json=data).status_code==201
        assert b.get(route).json()==[]
    assert a.get("/openapi.json").status_code==200


def test_private_evidence_export_account(clients):
    import io
    import zipfile
    from PIL import Image
    import pymupdf
    from docx import Document
    a,b=clients
    rec=a.post(ROOT+"/records",json=dict(title="學習測試",raw_text="原文資料",occurred_at="2026-12-01T01:00:00Z")).json()
    path=ROOT+"/records/"+rec["id"]+"/evidence"
    image=io.BytesIO()
    Image.new("RGB",(80,60),"green").save(image,"PNG")
    data={"file":("sample.png",image.getvalue(),"image/png")}
    assert b.post(path,files=data).status_code==404
    assert a.post(path,files={"file":("invalid.jpg",b"invalid")}).status_code==422
    uploaded=a.post(path,files=data)
    assert uploaded.status_code==201
    photo=uploaded.json()["id"]
    assert a.get(path).json()[0]["mime"]=="image/jpeg"
    obj=ROOT+"/evidence/"+photo
    assert a.get(obj).content.startswith(b"\xff\xd8")
    assert b.get(obj).status_code==b.delete(obj).status_code==404
    export=dict(records=[rec["id"]],photos=[photo],format="docx")
    assert b.post(ROOT+"/exports",json=export).status_code==404
    doc=Document(io.BytesIO(a.post(ROOT+"/exports",json=export).content))
    assert "原文資料" in "".join(p.text for p in doc.paragraphs) and len(doc.inline_shapes)==1
    pdf=a.post(ROOT+"/exports",json=dict(export,format="pdf"))
    assert pdf.status_code==200
    with pymupdf.open(stream=pdf.content,filetype="pdf") as d:
        assert "原文資料" in "".join(p.get_text() for p in d).replace(" ","")
        assert any(p.get_images() for p in d)
    with zipfile.ZipFile(io.BytesIO(a.get(ROOT+"/backup").content)) as backup:
        assert len(backup.namelist())==2 and rec["id"] in backup.read("trace.json").decode()
    with zipfile.ZipFile(io.BytesIO(b.get(ROOT+"/backup").content)) as backup:
        assert len(backup.namelist())==1 and rec["id"] not in backup.read("trace.json").decode()
    assert a.delete(ROOT+"/account?confirm=DELETE").status_code==204
    assert a.get(obj).status_code==401
    assert b.get(ROOT+"/profile").status_code==200


def test_private_autosave(clients):
    a,b=clients
    d=ROOT+"/draft"
    payload={"title":"草稿","raw_text":"原文","occurred_at":"2026-12-14T10:00:00+08:00"}
    assert a.put(d,json=payload).status_code==200
    assert b.get(d).json() is None
    assert a.get(d).json()["raw_text"]=="原文"
    assert a.delete(d).status_code==204
    assert a.get(d).json() is None


def test_suggestion_requires_confirmation(clients):
    a,b=clients
    record=a.post(ROOT+"/records",json=dict(title="測試",raw_text="今天學習程式設計。",occurred_at="2026-12-01T01:00:00Z")).json()
    path=ROOT+"/records/"+record["id"]
    suggestion=a.post(path+"/organize").json()
    assert suggestion["output"]["tags"]==["程式設計"]
    assert a.get(path).json()["learning"]==""
    job=ROOT+"/ai/jobs/"+suggestion["id"]
    assert b.get(job).status_code==404
    data={"learning":"我練習寫程式","tags":["程式"]}
    assert b.post(job+"/confirm",json=data).status_code==404
    applied=a.post(job+"/confirm",json=data).json()
    assert applied["raw_text"]==record["raw_text"]
    assert applied["learning"]==data["learning"]
    assert a.post(job+"/confirm",json=data).status_code==409
    assert a.get(job).json()["state"]=="accepted"
    assert a.delete(path).status_code==204
    assert a.get(job).status_code==404


def test_real_local_speech_when_installed(clients):
    from pathlib import Path
    wav=Path(".ai_cache/speech-test.wav")
    if not wav.exists() or not Path(".ai_cache/vosk-model-small-cn-0.22").is_dir():
        pytest.skip("Local Vosk model and synthetic test audio required")
    a,b=clients
    record=a.post(ROOT+"/records",json=dict(title="語音",raw_text="保留原文",occurred_at="2026-12-14T00:00:00Z")).json()
    route=ROOT+"/records/"+record["id"]
    evidence=a.post(route+"/evidence",files={"file":("voice.wav",wav.read_bytes())}).json()
    path=route+"/transcribe/"+evidence["id"]
    assert b.post(path).status_code==404
    job=a.post(path).json()
    assert job["state"]=="pending" and job["output"]["learning"]
    assert a.get(route).json()["learning"]==""
    result=a.post(ROOT+"/ai/jobs/"+job["id"]+"/confirm",json={"learning":"今天我學習了程式設計"}).json()
    assert result["raw_text"]=="保留原文" and result["learning"]=="今天我學習了程式設計"
    assert a.get(ROOT+"/evidence/"+evidence["id"]).content==wav.read_bytes()


def test_migration_and_catalog(clients,tmp_path):
    import sqlite3
    from database.import_contests import migrate
    src=tmp_path/"old.sqlite"
    with sqlite3.connect(src) as db:
        db.execute("CREATE TABLE contests(id INTEGER,title TEXT,url TEXT,deadline TEXT)")
        db.execute("INSERT INTO contests VALUES (1,'test','https://example.invalid/',NULL)")
    db.close()
    original=src.read_bytes()
    assert migrate(src,tmp_path/"out")["count"]==1
    assert original==src.read_bytes()
    a,b=clients
    rows=a.get(ROOT+"/opportunities").json()
    assert len(rows)==len({r["id"] for r in rows})
    camp=a.get(ROOT+"/opportunities?kind=camp").json()[0]
    assert camp["deadline"]=="2026-12-14"
    assert a.get(ROOT+"/opportunities?kind=workshop").json()[0]["levels"]==["高中","高職"]
    data={"opportunity_id":camp["id"]}
    path=ROOT+"/enrollments"
    key=a.post(path,json=data).json()["id"]
    data["status"]="registered"
    assert a.put(path+"/"+key,json=data).json()["status"]=="registered"
    assert b.put(path+"/"+key,json=data).status_code==404
    assert b.get(path).json()==[]


def test_login_separate_from_export_budget(tmp_path,monkeypatch):
    monkeypatch.setenv("TRACE_AUTH","local")
    c=TestClient(create_app(tmp_path))
    c.headers["X-Trace-Web"]="1"
    data=dict(email="qa@example.invalid",password="acceptance-user-1")
    for _ in range(20):
        assert c.post(ROOT+"/exports",json={}).status_code==401
    assert c.post(ROOT+"/exports",json={}).status_code==429
    response=c.post(ROOT+"/auth/register",json=data)
    assert response.status_code==201 and "HttpOnly" in response.headers["set-cookie"]
    token=response.json()["access_token"]
    assert c.post(ROOT+"/auth/restore").json()["access_token"]==token
    c.headers.pop("X-Trace-Web")
    assert c.post(ROOT+"/auth/restore").json()=={}
    c.headers["X-Trace-Web"]="1"
    assert c.post(ROOT+"/auth/logout",headers={"Authorization":"Bearer "+token}).status_code==204
    assert c.post(ROOT+"/auth/restore").json()=={}
    assert c.get(ROOT+"/profile",headers={"Authorization":"Bearer "+token}).status_code==401


def test_edit_history_calendar_and_catalog(clients):
    a,b=clients
    project=a.post(ROOT+"/projects",json={"title":"測試專案"}).json()
    pid=project["id"]
    when="2026-12-14T10:30:00+08:00"
    records=[]
    for n in range(3):
        raw=dict(project_id=pid,title=f"測試{n}",occurred_at=when,raw_text="原始內容",
                 problem="問題",solution="方法",reflection="反思",outcome="結果",tags=["實作"],draft=False)
        rid=a.post(ROOT+"/records",json=raw).json()["id"]
        path=ROOT+"/records/"+rid
        assert a.put(path,json=dict(raw,reflection="更新")).json()["reflection"]=="更新"
        assert a.get(path+"/revisions").json()[0]["snapshot"]["reflection"]=="反思"
        assert b.put(path,json=raw).status_code==404
        assert b.delete(path).status_code==404
        records.append(path)
    assert len(a.get(ROOT+"/records").json())==3
    event=dict(title="測試里程碑",kind="milestone",starts_at=when,project_id=pid)
    cal=ROOT+"/calendar"
    path=cal+"/"+a.post(cal,json=event).json()["id"]
    assert a.put(path,json=dict(event,status="done")).json()["status"]=="done"
    assert b.get(path).status_code==404
    assert a.delete(path).status_code==204
    assert a.get(cal).json()==[]
    for q,kind in [("長庚","camp"),("企劃撰寫","workshop"),("智慧科技","contest")]:
        results=a.get(ROOT+"/opportunities",params={"q":q,"kind":kind}).json()
        assert results and all(r["kind"]==kind and r["url"].startswith(("https://","http://")) for r in results)
    for path in records:
        assert a.delete(path).status_code==204
        assert a.get(path).status_code==404
    assert a.delete(ROOT+"/projects/"+pid).status_code==204


def test_personal_insights_calendar(clients):
    from icalendar import Calendar
    from services.api.google_personal import event_payload
    a,b=clients
    rec=[]
    for n in range(2):
        pid=a.post(ROOT+"/projects",json={"title":str(n)}).json()["id"]
        payload=dict(title=f"測試{n}",project_id=pid,occurred_at=f"2026-0{n+1}-01T00:00:00Z",
                     tags=["程式設計"],draft=False,motivation="好奇",objective="解題",contribution="除錯")
        rec.append(a.post(ROOT+"/records",json=payload).json())
    a.post(ROOT+"/records",json=dict(payload,draft=True,tags=["未確認"]))
    for year in [2027,2028]:
        goal=dict(university="國立虎尾科技大學",department="資訊工程系",channel="特殊選才",admission_year=year)
        assert a.post(ROOT+"/goals",json=goal).status_code==201
    analysis=a.get(ROOT+"/insights").json()
    assert analysis["months"]=={"2026-01":{"程式設計":1},"2026-02":{"程式設計":1}}
    assert len(analysis["links"])==1 and len(analysis["gaps"])==2
    assert sum(bool(g["official"]) for g in analysis["goals"])==1
    assert all(len(g["matches"])==2 for g in analysis["goals"])
    assert b.get(ROOT+"/insights").json()==dict(links=[],gaps=[],months={},goals=[])
    row=a.post(ROOT+"/calendar", json=dict(title="截止",kind="deadline",starts_at="2026-12-14T16:00:00Z")).json()
    parsed=Calendar.from_ical(a.get(ROOT+"/personal.ics").content)
    assert str(parsed.walk("VEVENT")[0].decoded("DTSTART"))=="2026-12-15"
    assert len(parsed.walk("VALARM"))==1
    assert not Calendar.from_ical(b.get(ROOT+"/personal.ics").content).walk("VEVENT")
    item=event_payload(row)
    assert item["start"]["date"]=="2026-12-15" and item["end"]["date"]=="2026-12-16"
    assert item["id"]==row["id"].replace("-","")
    assert a.post(ROOT+"/google/start").status_code in (403,503)
    assert '未同步' in a.get(ROOT+"/google/callback?state=invalid").text


def test_tag_and_reminder_isolation(clients):
    from datetime import datetime
    from export import TAIPEI_TZ
    a,b=clients
    now=datetime.now(TAIPEI_TZ).isoformat()
    a.post(ROOT+"/records",json=dict(title="tag",occurred_at=now,tags=["資料分析"],draft=False))
    r=a.post(ROOT+"/calendar",json=dict(title="due",starts_at=now,kind="deadline")).json()
    assert a.get(ROOT+"/tags").json()==[dict(tag="資料分析",records=1)]
    assert a.get(ROOT+"/notifications").json()[0]["event_id"]==r["id"]
    assert b.get(ROOT+"/tags").json()==b.get(ROOT+"/notifications").json()==[]
    a.put(ROOT+"/calendar/"+r["id"],json=dict(title="due",starts_at=now,kind="deadline",status="done"))
    assert a.get(ROOT+"/notifications").json()==[]
