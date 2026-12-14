from discovery.audit import audit


def test_audit_does_not_mutate():
    item = dict(id=1, deadline="2026-02-30", published_at="2026-02-30")
    before = item.copy()
    result = audit([item])
    assert item == before
    assert result["counts"] == dict(invalid_date=1, publication_match=1, missing_source=1)
