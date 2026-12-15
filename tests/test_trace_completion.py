"""Local data and rejection tests. No external model response is simulated."""
import pytest
from test_trace import clients, ROOT
from services.api.providers import check


def test_grounding():
    quote="我負責撰寫測試，記錄三次失敗。"
    def proposal(text,source=1):
        return check({"paragraphs":[dict(section=1,source=source,quote=quote,text=text)]},[quote],["過程"])
    assert proposal("我負責撰寫測試。")["paragraphs"]
    for text in ("我獲獎並拿下冠軍","準確率提升99%","我是組長","No Chinese here"):
        with pytest.raises(ValueError):
            proposal(text)
    with pytest.raises(ValueError):
        proposal(quote,2)


def test_no_provider_no_data_sent(clients,monkeypatch):
    a,_=clients
    monkeypatch.delenv("TRACE_OPENROUTER_KEY",raising=False)
    monkeypatch.delenv("TRACE_LOCAL_MODEL",raising=False)
    import uuid
    for provider in ("free","local"):
        body=dict(provider=provider,records=[str(uuid.uuid4())],headings=["開始"],consent=False)
        assert a.post(ROOT+"/compose",json=body).status_code==403
        body["consent"]=True
        assert a.post(ROOT+"/compose",json=body).status_code==503
        assert not a.get(ROOT+"/providers").json()[provider]["configured"]



def test_studio_private_drafts(clients):
    a,b=clients
    path=ROOT+"/studio"
    book=dict(title="個人草稿",template="課程學習成果",chapters=[dict(heading="動機",body="校對內容")])
    assert a.put(path,json=book).json()["revision"]==1
    assert a.put(path,json=book).status_code==409
    assert b.get(path).json()["draft"] is None
    assert a.get(path).json()["draft"]["title"]=="個人草稿"
    rec=a.post(ROOT+"/records",json=dict(title="佐證",occurred_at="2026-12-01T00:00:00Z")).json()
    assert b.post(path+"/docx",json=dict(book,records=[rec["id"]])).status_code==404
    assert b.post(path+"/pdf",json=dict(book,margin=100)).status_code==422


def test_verified_sources_and_plan(clients):
    a,b=clients
    rules=a.get(ROOT+"/admissions").json()
    assert len(rules)>=4
    for rule in rules:
        assert rule["source"].startswith("https://") and rule["review"]
        data=dict(university=rule["school"],department=rule["department"],channel=rule["channel"],admission_year=rule["year"])
        assert a.post(ROOT+"/goals",json=data).status_code==201
    a.put(ROOT+"/profile",json=dict(interests=["程式"]))
    insights=a.get(ROOT+"/insights").json()
    assert all(g["official"] and g["plan"] for g in insights["goals"])
    assert b.get(ROOT+"/insights").json()["goals"]==[]
    assert a.get(ROOT+"/opportunities?kind=resource").json()
    assert a.get(ROOT+"/opportunities",params=dict(q="邊緣運算應用實務")).json()[0]["deadline"]=="2026-12-24"


def test_recovery_backup_privacy(clients):
    a,b=clients
    body={"current":"trace-test-only-2026"}
    assert a.get(ROOT+"/privacy").json()["allow_cloud"] is False
    assert a.put(ROOT+"/privacy",json={"allow_cloud":True}).status_code==200
    assert not b.get(ROOT+"/privacy").json()["allow_cloud"]
    rid=a.post(ROOT+"/records",json={"title":"復原測試","occurred_at":"2026-11-10T20:00:00Z"}).json()["id"]
    target=ROOT+"/records/"+rid
    assert a.post(target+"/evidence",files={"file":("proof.txt",b"test")}).status_code==201
    backup=a.get(ROOT+"/backup").content
    restore=ROOT+"/account/restore"
    archive={"file":("trace.zip",backup)}
    assert b.post(restore,files=archive).status_code==422
    assert a.post(restore,files={"file":("trace.zip",backup+b"x")}).status_code==422
    assert a.delete(target).status_code==204
    assert a.post(restore,files=archive).json()["restored"]==2
    assert a.get(target).json()["title"]=="復原測試"
    assert a.post(restore,files=archive).json()["restored"]==0
    assert a.post(ROOT+"/account/revoke",json={}).json()["revoked"]>=1
    code=a.post(ROOT+"/account/code",json=body).json()["code"]
    reset=dict(recovery=code,email="student1@example.invalid",password="local-only-new-123456")
    assert a.post(ROOT+"/account/reset",json=dict(reset,email="student2@example.invalid")).status_code==403
    assert a.post(ROOT+"/account/reset",json=reset).status_code==200
    assert a.post(ROOT+"/account/reset",json=reset).status_code==403
    assert a.get(ROOT+"/records").status_code==401
    assert b.get(ROOT+"/records").status_code==200
    assert a.post(ROOT+"/auth/login",json={"email":reset["email"],"password":reset["password"]}).status_code==200


def test_model_numeric_integrity_and_attachment_ownership(clients):
    with pytest.raises(ValueError):
        check({"paragraphs":[dict(section=1,source=1,quote="共有10次測試",text="共有1次測試")]},["共有10次測試"],["測試"])
    a,b=clients
    row=a.post(ROOT+"/records",json={"title":"擷取","occurred_at":"2026-01-01T00:00:00Z"}).json()
    uid=a.post(ROOT+"/records/"+row["id"]+"/evidence",
        files={"file":("text.txt","附件驗證".encode())}).json()["id"]
    path=ROOT+"/evidence/"+uid+"/text"
    assert a.get(path).json()["text"]=="附件驗證"
    assert b.get(path).status_code==404
