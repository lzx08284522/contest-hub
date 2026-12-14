from calendar_sync.dedicated import allowed_target
from discovery.review import reviewed_evidence


def test_secondary_only():
    cid = "fixture@group.calendar.google.com"
    target = dict(id=cid, accessRole="owner", summary="Contest Hub")
    assert allowed_target(target, cid, "Contest Hub")
    for change in (dict(primary=True), dict(summary="personal"), dict(accessRole="reader"),
                   dict(id="other"), dict(deleted=True)):
        assert not allowed_target({**target, **change}, cid, "Contest Hub")


def test_deadline_quote_requires_match():
    row = dict(deadline="2027-01-05", deadline_evidence="初賽收件自115年12月2日至116年1月5日")
    source = "初賽收件自115 年12 月2 日至116 年1 月5 日"
    assert reviewed_evidence(row, source)
    assert not reviewed_evidence(row, source.replace("5 日", "6 日"))
    assert not reviewed_evidence(dict(row, deadline="2026-12-02"), source)
