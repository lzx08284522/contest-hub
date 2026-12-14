"""Non-destructive browser acceptance on the installed Trace web app."""
import hashlib
import json
import secrets
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

base = 'http://127.0.0.1:8000/'
out = Path('.ai_cache/auth-evidence')
out.mkdir(parents=True, exist_ok=True)
js = Path('apps/mobile/build/web/main.dart.js').read_bytes()


def exercise(pw, engine, ordinary):
    name = engine + ('-normal' if ordinary else '-fresh')
    email = 'qa-' + secrets.token_hex(9) + '@example.invalid'
    password = secrets.token_hex(12)
    log = []
    opts = dict(args=['--enable-unsafe-swiftshader'], headless=not ordinary)
    if engine == 'edge':
        opts['channel'] = 'msedge'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        def open_window():
            context = pw.chromium.launch_persistent_context(
                profile, viewport={'width':1366,'height':900}, **opts)
            page = context.pages[0]
            page.set_default_timeout(12000)
            page.on('console', lambda msg: log.append(['console',msg.type,msg.text[:110]])
                    if msg.type in ('warning','error') else None)
            page.on('pageerror', lambda e: log.append(['pageerror',str(e)[:90]]))
            def trace(response):
                path=response.url.removeprefix(base).split('?')[0]
                if path.startswith('api/'):
                    log.append([response.request.method,path,response.status])
            page.on('response', trace)
            with page.expect_response('**/main.dart.js') as result:
                page.goto(base)
            assert result.value.body()==js
            log.append(['js', hashlib.sha256(js).hexdigest(), result.value.headers.get('cache-control')])
            enable(page)
            return page

        def enable(page):
            page.wait_for_function("!!document.querySelector('flt-semantics-placeholder')")
            page.evaluate("document.querySelector('flt-semantics-placeholder').click()")
            page.wait_for_timeout(420)

        def btn(label):
            return page.get_by_role('button',name=label,exact=True).first

        def enter(index,value):
            field = page.get_by_role('textbox', name=['電子郵件','密碼'][index]).filter(visible=True).first
            field.click()
            page.wait_for_timeout(250)
            page.keyboard.press('Control+a')
            page.keyboard.insert_text(value)
            page.wait_for_timeout(220)

        def send(label,action,expected):
            with page.expect_response(base+'api/v1/auth/'+action) as r:
                btn(label).click()
            assert r.value.status==expected, (action,r.value.status)
            page.wait_for_timeout(490)

        def home(stage):
            btn('快速紀錄').wait_for()
            page.screenshot(path=out/(name+'-'+stage+'.png'))
            cookies=[c for c in page.context.cookies() if c['name']=='trace_session_8000']
            assert len(cookies)==1 and cookies[0]['httpOnly'] and cookies[0]['sameSite']=='Strict'
            log.append([stage, page.evaluate("async()=>[localStorage.length,sessionStorage.length,(await navigator.serviceWorker.getRegistrations()).length,await caches.keys()]")])

        def logout():
            page.get_by_role('tab',name='個人').first.click()
            send('登出','logout',204)
            btn('登入').wait_for()
            assert not any(c['name']=='trace_session_8000' for c in page.context.cookies())

        page = open_window()
        try:
            enter(0,email)
            enter(1,password)
            send('登入','login',401)
            btn('第一次使用？註冊帳號').click()
            send('建立帳號','register',201)
            home('registered')
            page.reload()
            enable(page)
            home('reload')
            logout()
            enter(0,email)
            enter(1,password+'x')
            send('登入','login',401)
            page.screenshot(path=out/(name+'-wrong.png'))
            enter(1,password)
            btn('第一次使用？註冊帳號').click()
            send('建立帳號','register',409)
            btn('已有帳號，返回登入').click()
            send('登入','login',200)
            home('login')
            page.context.close()
            page = open_window()
            home('reopen')
            logout()
            page.reload()
            enable(page)
            btn('登入').wait_for()
            assert not any(x[0]=='pageerror' for x in log)
            print(name,'PASS',flush=True)
        except Exception:
            if not page.is_closed():
                page.screenshot(path=out/(name+'-failure.png'))
            raise
        finally:
            (out/(name+'.json')).write_text(json.dumps(log,indent=2),'utf8')
            page.context.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        for engine in sys.argv[1:] or ['chromium','edge']:
            for ordinary in (False,True):
                exercise(pw,engine,ordinary)

