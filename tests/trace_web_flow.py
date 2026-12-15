"""Run from repo root with the local Traditional Chinese speech fixture."""
import sys, threading, socket, tempfile, os
import secrets, sqlite3
import docx
import pymupdf
os.environ['TRACE_AUTH'] = 'local'
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import uvicorn
from services.api.main import create_app
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    live = '--live' in sys.argv
    email = 'qa-'+secrets.token_hex(7)+'@example.invalid'
    password = secrets.token_hex(10)
    app = create_app(Path(d))
    sock = socket.socket()
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level='error', access_log=False))
    thread = threading.Thread(target=server.run, kwargs={'sockets': [sock]}, daemon=True)
    if live:
        port=8000
        sock.close()
    else:
        thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=['--enable-unsafe-swiftshader', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-audio-capture=' + str(Path('.ai_cache/speech-test.wav').resolve())])
            page = browser.new_page(viewport={'width': 1366, 'height': 900}, locale='zh-TW')
            page.on('pageerror', lambda e: print('pageerror', str(e)[:100]))
            page.on('response', lambda r: print('http', r.status, r.url.split('?')[0].split('/')[-1][:40]) if r.status >= 400 else None)
            page.goto(f'http://127.0.0.1:{port}/')
            page.wait_for_function("!!document.querySelector('flt-semantics-placeholder')")
            page.evaluate("document.querySelector('flt-semantics-placeholder')?.click()")
            page.wait_for_timeout(400)
            page.set_default_timeout(12000)
            page.get_by_role('button', name='第一次使用？註冊帳號').click()
            for i, txt in enumerate([email, password]):
                box = page.get_by_role('textbox').nth(i)
                box.click()
                page.wait_for_timeout(300)
                page.keyboard.type(txt, delay=35)
            page.get_by_role('button', name='建立帳號').click()

            def click(name):
                page.get_by_text(name, exact=True).first.click(timeout=3500)
                page.wait_for_timeout(450)
            page.wait_for_timeout(1200)


            def fill(name, value):
                page.get_by_role('textbox', name=name).click()
                page.wait_for_timeout(280)
                page.keyboard.insert_text(value)
                page.wait_for_timeout(250)
            if '--management' in sys.argv:
                if live or port==8000:
                    raise RuntimeError('isolated only')
                from trace_manage import check_management
                check_management(page,fill)
                sys.exit(0)
            click('快速紀錄')
            fill('標題', '程式設計筆記')
            fill('學習動機','驗收報告內容')
            fill('學習目標','繁體中文匯出')
            fill('個人分工','自動化測試')
            fill('原始紀錄', '今天學會了寫程式，測試時遇到錯誤。')
            page.get_by_role('switch').click()
            page.wait_for_timeout(1000)
            click('儲存')
            page.wait_for_timeout(500)

            def menu(name):
                page.get_by_role('button', name='Show menu').first.click(force=True)
                page.wait_for_timeout(550)
                page.get_by_role('menuitem', name=name).first.click(timeout=2500)
                page.wait_for_timeout(400)

            def upload(path):
                with page.expect_file_chooser() as fc:
                    menu('上傳照片、文件或 WAV')
                with page.expect_response(lambda r: r.url.endswith('/evidence') and r.request.method == 'POST') as resp:
                    fc.value.set_files(path)
                assert resp.value.status == 201
                page.wait_for_timeout(500)
            page.screenshot(path='.ai_cache/evidence.png')
            upload('.ai_cache/evidence.png')
            menu('錄音並轉文字')
            page.wait_for_timeout(3200)
            page.get_by_role('button', name='停止並儲存').click()
            page.get_by_role('button', name='確認採用').click(timeout=18000)
            page.wait_for_timeout(800)
            for label, ext in [('匯出 PDF', 'pdf'), ('匯出 Word', 'docx')]:
                menu(label)
                page.get_by_role('checkbox').first.click()
                with page.expect_download(timeout=18000) as download:
                    page.get_by_role('button', name='確認匯出').click()
                download.value.save_as('.ai_cache/result.' + ext)
                print('download', ext)
                page.wait_for_timeout(650)
            page.screenshot(path='.ai_cache/desktop.png')
            page.get_by_role('tab', name='歷程').first.click()
            page.wait_for_timeout(500)
            assert '程式設計筆記' in page.locator('body').aria_snapshot()
            with pymupdf.open('.ai_cache/result.pdf') as pdf:
                assert '程式設計筆記' in ''.join((pg.get_text() for pg in pdf))
            word = docx.Document('.ai_cache/result.docx')
            assert len(word.inline_shapes) == 1
            assert any(('學習內容' in p.text and '學習' in p.text[4:] for p in word.paragraphs))
            page.get_by_role('button', name='匯出時間軸報告').first.click()
            page.get_by_role('checkbox').first.click()
            page.get_by_role('button',name='預覽報告內容').first.click()
            page.wait_for_timeout(650)
            assert '驗收報告內容' in page.locator('body').aria_snapshot()
            page.screenshot(path='.ai_cache/preview.png')
            with page.expect_download() as batch:
                page.get_by_role('button', name='DOCX', exact=True).first.click()
            batch.value.save_as('.ai_cache/timeline.docx')
            assert any(('程式設計筆記' in p.text for p in docx.Document('.ai_cache/timeline.docx').paragraphs))
            page.wait_for_timeout(600)
            page.get_by_role('tab', name='探索').first.click()
            page.wait_for_timeout(650)
            fill('搜尋活動、科別或主辦單位', '智慧科技競賽')
            page.wait_for_timeout(500)
            assert '智慧科技競賽' in page.locator('body').aria_snapshot()
            page.get_by_role('button', name='收藏').first.click()
            page.wait_for_timeout(700)
            page.get_by_role('button', name='加入個人日曆').first.click()
            page.wait_for_timeout(900)
            page.get_by_role('tab',name='日曆').first.click()
            page.wait_for_timeout(650)
            page.get_by_role('button',name='切換週曆').first.click()
            page.wait_for_timeout(650)
            assert '一週安排' in page.locator('body').aria_snapshot()
            with page.expect_download() as ics:
                page.get_by_role('button',name='匯出 ICS').first.click()
            ics.value.save_as('.ai_cache/personal.ics')
            from icalendar import Calendar
            parsed=Calendar.from_ical(Path('.ai_cache/personal.ics').read_bytes())
            assert len(parsed.walk('VALARM'))==1
            page.get_by_role('button',name='切換月曆').first.click()
            for width in (820, 390):
                page.set_viewport_size({'width': width, 'height': 860})
                page.wait_for_timeout(500)
                page.get_by_role('tab', name='日曆').first.click()
                page.wait_for_timeout(600)
                page.screenshot(path=f'.ai_cache/check-{width}.png')
            assert '智慧科技競賽' in page.locator('body').aria_snapshot()
            if not live:
                with sqlite3.connect(Path(d)/'local.sqlite') as test_db:
                    assert test_db.execute("UPDATE sessions SET expires=0").rowcount==1
                page.reload()
                page.wait_for_function("!!document.querySelector('flt-semantics-placeholder')")
                page.evaluate("document.querySelector('flt-semantics-placeholder').click()")
                page.get_by_role('button',name='登入',exact=True).wait_for()
                assert '已到期' in page.locator('body').aria_snapshot()
                for name,value in [('電子郵件',email),('密碼',password)]:
                    fill(name,value)
                page.get_by_role('button',name='登入',exact=True).click()
                page.get_by_role('button',name='快速紀錄').wait_for()
                assert '程式設計筆記' in page.locator('body').aria_snapshot()
                print('EXPIRED SESSION AND RELOGIN PASS')
            print('FLOW PASS',port)
    finally:
        server.should_exit = True
        if not live:
            thread.join(5)
