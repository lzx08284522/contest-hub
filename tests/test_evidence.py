from types import SimpleNamespace

from parsers.contest_analyzer import ContestAnalyzer


def test_unsubstantiated_claims():
    fake = SimpleNamespace(generate_json=lambda *a, **kw: SimpleNamespace(data={
        "deadline": "2026-01-01", "awards": "gold", "admission_tier": "A",
        "admission_basis": "automatic", "verification_status": "verified"}))
    analyze = ContestAnalyzer(fake).analyze
    row = analyze("公告 2026-01-01，作品截止日期 2026-02-01")
    assert row["deadline"] is row["awards"] is row["admission_basis"] is None
    assert row["verification_status"] == "unverified"
    assert row["admission_tier"] == "D"
    line = "報名截止：115年3月5日"
    assert analyze(line)["evidence"]["deadline"] == [line]
    assert analyze(line + "\n報名至 115年4月5日")["deadline"] is None

def test_value_is_derived_from_source():
    fake = SimpleNamespace(generate_json=lambda *a, **kw: SimpleNamespace(data={
        "admission_tier": "A", "admission_basis": "招生簡章"}))
    analyze = ContestAnalyzer(fake).analyze
    assert analyze("招生簡章")["admission_tier"] == "D"
    assert analyze("電子科實作訓練")["admission_tier"] == "C"
    assert analyze("學習歷程多元表現")["admission_tier"] == "B"
