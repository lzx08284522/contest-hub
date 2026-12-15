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

