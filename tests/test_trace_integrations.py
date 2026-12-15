import pytest
from services.api.providers import check, free_model


def test_cloud_selection(monkeypatch):
    monkeypatch.setenv("TRACE_TEXT_MODEL","other/paid")
    monkeypatch.setenv("TRACE_VISION_MODEL","org/vision:free")
    assert free_model()=="openrouter/free"
    assert free_model(True)=="org/vision:free"


def test_official_not_personal():
    source="我練習電路設計"
    item=dict(section=1,source=1,quote=source,text=source,skills=["電路"])
    assert check(dict(paragraphs=[item]),[source],["歷程"])
    for update in [dict(skills=["機器人"]),dict(text="保證錄取此科系"),dict(source=2)]:
        with pytest.raises(ValueError):
            check(dict(paragraphs=[item|update]),[source,"官方條件（非個人成果）"+source],["歷程"])

def test_deadline_and_change_review():
    from discovery.trace_watch import evaluate
    row=dict(deadline="2026-12-24",eligibility_quote="本市高中職",deadline_evidence="報名截止為115年12月24日")
    text="限本市高中職 報名截止為115年12月24日"
    current=evaluate(row,text,{},"2026-12-24")
    assert not current["review"] and not current["expired"]
    assert evaluate(row,text+"補充",current,"2026-12-25")["review"]
    assert evaluate(row,text.replace("本市","他市"),{},"2026-12-25")["review"]
    assert evaluate(row,text.replace("24日","21日"),{},"2026-12-25")["review"]


def test_admission_page_and_goal_scope():
    from services.api.insights import ADMISSIONS
    from services.api.providers import Request,collect
    from services.api import store
    from fastapi import HTTPException
    from uuid import uuid4
    import sqlite3
    assert len(ADMISSIONS)>=8
    assert all(r["source"].endswith("#page="+str(r["page"])) and r["seats"]>0 for r in ADMISSIONS)
    assert next(r for r in ADMISSIONS if r.get("code")=="1071012")["page"]==99
    db=sqlite3.connect(":memory:")
    db.row_factory=sqlite3.Row
    db.executescript(store.SCHEMA)
    rid,gid=str(uuid4()),str(uuid4())
    store.save(db,"a","records",rid,{"title":"學習測試"})
    store.save(db,"b","goals",gid,{"university":"國立臺北科技大學","department":"資訊工程系","channel":"四技二專特殊選才","admission_year":2027})
    request=Request(records=[rid],goal=gid,headings=["選材"],provider="free",consent=True,supplement="補充回答")
    with pytest.raises(HTTPException) as error:
        collect(db,"a",request)
    assert error.value.status_code==404
    db.execute("UPDATE entries SET owner='a' WHERE kind='goals'")
    sources,images=collect(db,"a",request)
    assert sources[1]=="補充回答" and "1041004" in sources[-1] and not images
    db.close()
