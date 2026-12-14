from threading import Thread

import pytest
from werkzeug.serving import make_server

from app import app


@pytest.mark.parametrize("width", [390, 1440])
def test_flask_pages(width):
    playwright = pytest.importorskip("playwright.sync_api")
    server = make_server("127.0.0.1", 0, app)
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with playwright.sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": width, "height": 844},
                                    service_workers="block")
            base = f"http://127.0.0.1:{server.server_port}"
            page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base + "/")
                       else r.abort())
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
            for path in ["/dashboard", "/", "/calendar", "/favorites", "/settings", "/portfolio"]:
                assert page.goto(base + path).ok
                assert page.locator("body").inner_text().strip()
                if page.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
                    errors.append(path + " overflow")
                if page.evaluate("window.CH_LINKS && CH_LINKS.calendar !== '/calendar'"):
                    errors.append(path + " navigation")
            browser.close()
            assert not errors, errors
    finally:
        server.shutdown()
        worker.join()
        server.server_close()
