"""Real local app, empty browser profile, then close tab and cold-start offline."""
from playwright.sync_api import sync_playwright
from pathlib import Path

url="http://127.0.0.1:8000/"
out=Path(".ai_cache/trace-offline")
out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
    for channel,width in [(None,390),("msedge",1280)]:
        browser=pw.chromium.launch(channel=channel,args=["--enable-unsafe-swiftshader"])
        ctx=browser.new_context(viewport={"width":width,"height":850})
        page=ctx.new_page()
        page.goto(url)
        page.wait_for_function("navigator.serviceWorker.controller !== null",timeout=20000)
        paths=page.evaluate("async()=> (await (await caches.open((await caches.keys()).find(k=>k.startsWith('trace-public-')))).keys()).map(r=>new URL(r.url).pathname)")
        assert '/' in paths and '/main.dart.js' in paths and not any(p.startswith(('/api','/studio')) for p in paths)
        assert '/assets/fonts/NotoSansTC.ttf' in paths
        page.close()
        ctx.set_offline(True)
        page=ctx.new_page()
        page.on('pageerror',lambda exc:print(str(exc)[:120]))
        assert page.goto(url).from_service_worker
        page.wait_for_selector('#offline')
        page.wait_for_function("!!document.querySelector('flt-semantics-placeholder')")
        page.evaluate("document.querySelector('flt-semantics-placeholder').click()")
        page.get_by_role('button',name="登入",exact=True).wait_for()
        page.wait_for_timeout(800)
        page.screenshot(path=out/f"{width}.png")
        ctx.set_offline(False)
        page.wait_for_selector('#offline',state='detached')
        print(channel or "chromium",width,"PASS",len(paths),"public files")
        browser.close()
