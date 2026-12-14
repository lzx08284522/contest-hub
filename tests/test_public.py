import app
from portfolio import render_portfolio_html


def test_public_mode(client, monkeypatch):
    monkeypatch.setitem(app.app.config, "PUBLIC_MODE", True)
    assert client.post("/add").status_code == 403
    assert client.post("/api/admin/refresh").status_code == 403
    assert b'href="/add"' not in client.get("/").data
    assert client.get("/portfolio").headers["Cache-Control"] == "no-store"
    assert client.get("/portfolio/download/abcdef").status_code == 404


def test_portfolio_escapes_text():
    html = render_portfolio_html({"reflection": "<script>bad()</script>"}, photos=[], style="tech")
    assert "&lt;script&gt;" in html and "<script>bad()" not in html


def test_snapshot_guard():
    import pytest
    from discovery.verify_exports import check_retention
    row = dict(id=7, url="https://example.edu.tw", deadline="2027-01-01")
    for invalid in ([], [dict(row, id=3)], [dict(row, deadline=None)]):
        with pytest.raises(ValueError):
            check_retention([row], invalid)
    check_retention([row], [dict(row, deadline=None, deadline_source="manual")])


def test_local_calendar_is_live_and_private(client, monkeypatch):
    import crawler
    import db
    db.upsert(crawler.make_row(title="Local test", url="https://example.edu.tw/private",
                               deadline="2099-05-01", organizer="Test", summary="test", source="manual"))
    data = client.get("/data/contests.json")
    assert data.json["items"][0]["title"] == "Local test"
    assert "no-store" in data.headers["Cache-Control"]
    assert b"Local test" in client.get("/data/contests.ics").data
    monkeypatch.setitem(app.app.config, "PUBLIC_MODE", True)
    assert b"Local test" not in client.get("/data/contests.json").data
