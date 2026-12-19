import pytest
from datetime import datetime
from services.api.providers import check, LIMIT, TAIPEI_TZ
from services.api import store
from test_trace import clients, ROOT


def test_quota_blocks_without_outbound_call(clients,tmp_path,monkeypatch):
    a,b=clients
    monkeypatch.setenv("TRACE_LOCAL_MODEL","test-quota-only")
    record=a.post(ROOT+"/records",json=dict(title="額度",occurred_at="2026-12-10T12:00:00Z")).json()
    req=dict(provider="local",consent=True,records=[record["id"]],headings=["測試"])
    assert a.post(ROOT+"/compose",json=req).status_code==403
    a.put(ROOT+"/privacy",json=dict(allow_local=True)).raise_for_status()
    with store.connection(tmp_path/"local.sqlite") as db:
        owner=db.execute("select owner from entries where kind='records'").fetchone()[0]
        for i in range(LIMIT):
            store.save(db,owner,"ai_jobs",str(i),dict(provider="local",day=datetime.now(TAIPEI_TZ).date().isoformat(),state="failed"))
    assert a.post(ROOT+"/compose",json=req).status_code==429
    assert b.get(ROOT+"/providers").json()["local"]["remaining"]==0


@pytest.mark.parametrize("quote,text",[("我沒有得獎","我成功得獎"),("同學負責外殼","我負責外殼")])
def test_credit(quote,text):
    with pytest.raises(ValueError):
        check(dict(paragraphs=[dict(section=1,source=1,quote=quote,text=text)]),[quote],["成果"])


def test_advice_requires_verified_quote():
    source="我練習程式設計"
    for quote,advice in [("沒有這段引文","請補充專題"),(source,"保證錄取")]:
        with pytest.raises(ValueError):
            check(dict(paragraphs=[dict(section=1,source=1,quote=source,text=source)],
                       advice=[dict(source=1,quote=quote,suggestion=advice)]),[source],["經驗"])
