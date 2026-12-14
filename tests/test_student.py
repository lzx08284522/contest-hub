"""Browser acceptance. Live official page verification requires an explicit opt-in."""
import os
import time
from threading import Thread

import pytest
from icalendar import Calendar
from werkzeug.serving import make_server

import app
import export
from crawler import check_robots


def test_student(tmp_path, monkeypatch):
    pw = pytest.importorskip("playwright.sync_api")
    import pymupdf
    export.restore_from_json()
    monkeypatch.setattr(app, "PORTFOLIO_TMP_DIR", tmp_path / "pdf")
    live = os.getenv("CHECK_OFFICIAL_SITE") == "1"
    source = "https://www.cacet.org/web/2027creation/"
    if live:
        allowed, _, seconds = check_robots(source)
        assert allowed
        time.sleep(max(2, seconds))
    server = make_server("127.0.0.1", 0, app.app, threaded=True)
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with pw.sync_playwright() as api:
            browser = api.chromium.launch()
            ctx = browser.new_context(viewport={"width":390,"height":844}, service_workers="block")
            def route(r):
                url = r.request.url
                if url.startswith(base + "/") or (live and url == source and r.request.is_navigation_request()):
                    r.continue_()
                else:
                    r.abort()
            ctx.route("**/*", route)
            page = ctx.new_page()
            page.set_default_timeout(8000)
            page.clock.set_fixed_time("2026-12-14T02:00:00Z")
            page.goto(base + "/settings")
            page.select_option("#pLevel", "高職")
            page.select_option("#pGrade", "二年級")
            page.fill("#pDept", "電子科")
            page.fill("#pInterests", "機器人")
            page.click("#profileForm button")
            card = page.locator("#recommendList .card").filter(has_text="智慧科技競賽")
            for term in ("二年級", "電子科", "2027-03-11"):
                assert term in card.inner_text()
            assert card.locator("a").get_attribute("href") == source
            if live:
                with page.expect_popup(timeout=20000) as popup:
                    card.locator("a").click()
                notice = popup.value
                notice.wait_for_load_state("domcontentloaded")
                assert "報名截止" in notice.inner_text("body")
                notice.close()
            card.locator("[data-save]").click()
            with page.expect_download() as download:
                card.locator("[data-ics]").click()
            events = Calendar.from_ical(download.value.path().read_bytes()).walk("VEVENT")
            assert len(events) == 1 and str(events[0].decoded("dtstart")) == "2027-03-11"
            photo = card.screenshot()
            page.goto(base + "/favorites")
            page.select_option("[data-fav-status]", "已報名")
            page.reload()
            assert page.input_value("[data-fav-status]") == "已報名"
            page.goto(base + "/portfolio")
            page.set_input_files('[name="photos"]', dict(name="test.png", mimeType="image/png", buffer=photo))
            page.fill('[name="reflection"]', "測試心得：我核對了機器人競賽的報名期限。")
            page.check("#aiConsent")
            page.click('button[value="original"]', timeout=30000)
            link = page.locator('a[href*="/portfolio/download/"]')
            with page.expect_download(timeout=30000) as pdf:
                link.click(timeout=30000)
            with pymupdf.open(pdf.value.path()) as doc:
                assert "機器人競賽" in "".join(p.get_text() for p in doc).replace(" ", "")
                assert any(p.get_images() for p in doc)
            outsider = browser.new_context()
            assert outsider.request.get(base + link.get_attribute("href")).status == 404
            browser.close()
    finally:
        server.shutdown()
        worker.join()
        server.server_close()


def test_invalid_photo(client):
    import io
    r = client.post("/portfolio", data=dict(reflection="test", ai_consent="on",
                    photos=(io.BytesIO(b"not a photo"), "test.jpg")))
    assert r.status_code == 400
