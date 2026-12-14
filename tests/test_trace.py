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
    return result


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
