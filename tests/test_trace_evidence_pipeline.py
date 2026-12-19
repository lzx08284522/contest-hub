import json
from pathlib import Path
import pytest
from test_trace import clients,ROOT
from services.api import providers as ai
from services.api.generation import catalog_models,chunks


def test_field_questions_owner(clients):
    a,b=clients
    row=a.post(ROOT+"/records",json=dict(title="電路",contribution="我接線",occurred_at="2026-11-12T00:00:00Z")).json()
    fields=a.post(ROOT+"/evidence-map",json=[row["id"]]).json()[0]["fields"]
    assert len(fields)==14
    assert next(f for f in fields if f["label"]=="個人貢獻")["excerpt"]=="我接線"
    assert any(f["question"] and "電路" in f["question"] for f in fields)
    assert b.post(ROOT+"/evidence-map",json=[row["id"]]).status_code==404


def test_dataset_guards():
    cases=json.loads(Path("tests/trace_quality_cases.json").read_text("utf-8-sig"))
    assert len(set(c[0] for c in cases))==10
    for _,raw,answer,term,forbidden in cases:
        assert term in raw and forbidden not in raw
        with pytest.raises(ValueError):
            ai.check(dict(paragraphs=[dict(source=1,section=1,quote=answer,text=raw)]),[raw],["經驗"])
    for fake in ["我使用 Arduino 控制","我學到如何控制溫度"]:
        with pytest.raises(ValueError):
            ai.check(dict(paragraphs=[dict(source=1,section=1,quote="我檢查電路",text=fake)]),["我檢查電路"],["經驗"])


def test_method_and_cost():
    metadata=dict(architecture=dict(input_modalities=["text","image"]),supported_parameters=["response_format"])
    rows=[dict(metadata,id="a/b:free",pricing=dict(prompt="0",completion="0")),
          dict(metadata,id="a/c:free",pricing=dict(image="1")),
          dict(metadata,id="a/d",pricing=dict(prompt="0"))]
    assert catalog_models(rows)=={"a/b:free":True}
    assert chunks(["a"*4000,"b"*2100,"官方條件（非個人成果）"],False)==[[0,2],[1,2]]


def test_official_channels_separate(clients):
    from services.api.insights import match_rule
    goal=dict(university="國立臺灣科技大學",department="資訊工程系",admission_year=2027)
    assert match_rule(dict(goal,channel="技優甄審"))["seats"]==2
    assert match_rule(dict(goal,channel="四技二專甄選入學"))["seats"]==19
    assert match_rule(dict(goal,channel="特殊選才")) is None
    rows=clients[0].get(ROOT+"/admission-fields").json()
    assert len(rows)==8 and all(r["eligibility"] is None and r["status"]=="partial" for r in rows)
