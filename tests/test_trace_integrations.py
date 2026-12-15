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
