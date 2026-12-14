from threading import Thread

import pytest
from flask import Flask
from werkzeug.serving import make_server

from app import DOCS_DIR
from discovery.review import verify_text


def test_fragmented_registration():
    assert verify_text("報名時間\n：\n即日起至\n116\n年2月19日", "2027-02-19")
    assert not verify_text("報名時間：116年2月19日至116年3月1日", "2027-02-19")


def test_pages_offline():
    pw = pytest.importorskip("playwright.sync_api")
    site = Flask("preview", static_folder=str(DOCS_DIR), static_url_path="/contest-hub")
    server = make_server("127.0.0.1", 0, site, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with pw.sync_playwright() as api:
            browser = api.chromium.launch()
            page = browser.new_page()
            base = f"http://127.0.0.1:{server.server_port}/contest-hub/"
            page.route("https://**/*", lambda r: r.abort())
            page.goto(base + "index.html")
            page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=8000)
            page.context.set_offline(True)
            page.goto(base + "calendar.html")
            page.click('[data-view="list"]')
            page.locator("[data-i]").first.wait_for(timeout=5000)
            page.goto(base + "favorites.html")
            assert page.inner_text("#favoritesContainer")
            browser.close()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
