from datetime import datetime, timezone
from threading import Thread

import pytest
from flask import Flask
from werkzeug.serving import make_server

import app
import export


@pytest.mark.parametrize("static,width", [(False, 390), (False, 1440), (True, 390)])
def test_user_journey(static, width, monkeypatch, tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    monkeypatch.setenv("AI_PROVIDER", "mock")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("AI_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(app, "PORTFOLIO_TMP_DIR", tmp_path / "jobs")
    export.restore_from_json()
    pages = Flask("preview", static_folder=str(app.DOCS_DIR), static_url_path="/contest-hub")
    server = make_server("127.0.0.1", 0, pages if static else app.app, threaded=True)
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    base = f"http://127.0.0.1:{server.server_port}/" + ("contest-hub/" if static else "")
    try:
        with pw.sync_playwright() as driver:
            browser = driver.chromium.launch()
            page = browser.new_page(viewport={"width": width, "height": 850},
                                    timezone_id="Asia/Taipei", service_workers="block")
            page.set_default_timeout(5000)
            page.clock.set_fixed_time(datetime(2026, 12, 14, 4, tzinfo=timezone.utc))
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())

            def visit(path):
                assert page.goto(base + path + (".html" if static else "")).ok

            visit("index" if static else "")
            page.fill("#searchInput", "正修科技大學")
            if not static:
                page.press("#searchInput", "Enter")
                page.select_option("#levelSelect", "高職")
                page.wait_for_url("**/*q=*")
            save = page.locator('[data-save*="academic.csu"]')
            save.click()
            assert save.inner_text() == "取消收藏"
            visit("favorites")
            page.select_option("[data-fav-status]", "準備報名")
            page.reload()
            assert page.input_value("[data-fav-status]") == "準備報名"
            page.click("[data-fav-del]")
            assert not page.locator("[data-fav-status]").count()
            visit("settings")
            page.select_option("#pLevel", "高職")
            page.fill("#pInterests", "專題製作")
            page.click("#profileForm button")
            page.locator("#recommendList").get_by_text("2027全國高中職學校專題製作競賽").wait_for()
            visit("calendar")
            page.click('[data-view="list"]')
            page.fill("#calKeyword", "正修")
            page.click("[data-i]")
            assert "2027-02-19" in page.inner_text("#modalBody")
            assert "academic.csu" in page.get_attribute("#modalLink", "href")
            if not static and width == 1440:
                visit("portfolio")
                page.fill('[name="reflection"]', "測試心得：我練習了分工與紀錄。")
                page.check("#aiConsent")
                page.click('button[value="original"]', timeout=30000)
                link = page.locator('a[href*="/portfolio/download/"]')
                with page.expect_download(timeout=30000) as event:
                    link.click(timeout=30000)
                import pymupdf
                with pymupdf.open(event.value.path()) as pdf:
                    assert "分工與紀錄" in "".join(p.get_text() for p in pdf).replace(" ", "")
            assert not errors
            browser.close()
    finally:
        server.shutdown()
        worker.join()
        server.server_close()
