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
