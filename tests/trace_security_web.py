"""Run destructive account actions only against a temporary Trace database."""
import os
import secrets
import socket
import sys
import tempfile
import threading
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path.cwd()))
os.environ["TRACE_AUTH"]="local"
from services.api.main import create_app

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    sock=socket.socket()
    sock.bind(("127.0.0.1",0))
    port=sock.getsockname()[1]
    assert port!=8000
    base=f"http://127.0.0.1:{port}/"
    server=uvicorn.Server(uvicorn.Config(create_app(Path(tmp)),access_log=False,log_level="error"))
    thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            page=browser.new_page(viewport={"width":390,"height":844},permissions=["notifications"])
            page.set_default_timeout(8000)
            page.on("dialog",lambda d:d.accept())
            errors=[]
            page.on("pageerror",lambda e:errors.append(e.name))
            api=page.context.request
            email=secrets.token_hex(10)+"@example.invalid"
            password=secrets.token_hex(12)
            def enter(which):
                global headers
                r=api.post(base+"api/v1/auth/"+which,headers={"X-Trace-Web":"1"},data=dict(email=email,password=password))
                assert r.ok
                headers={"Authorization":"Bearer "+r.json()["access_token"]}
                page.goto(base+"studio/#security")
                page.locator("#privacy").wait_for(state="attached")
            enter("register")
            r=api.post(base+"api/v1/records",headers=headers,data={"title":"安全驗收","occurred_at":"2026-12-15T00:00:00Z"})
            assert r.ok
            rid=r.json()["id"]
            assert api.post(base+"api/v1/records/"+rid+"/evidence",headers=headers,
                            multipart={"file":{"name":"note.txt","mimeType":"text/plain","buffer":b"safe"}}).ok
            page.reload()
            page.locator("#allow_local").check()
            page.click("#privacy")
            page.get_by_text("隱私設定已儲存",exact=True).first.wait_for()
            page.get_by_text("截止提醒與背景通知").click()
            page.click("#notify")
            page.wait_for_function("document.querySelector('#securityResult').textContent.includes('背景')")
            page.click("#mute")
            page.get_by_text("已停止通知",exact=True).first.wait_for()
            page.get_by_text("個人資料備份及復原").click()
            file=Path(tmp)/"saved.zip"
            with page.expect_download() as dl:
                page.click("#backup")
            dl.value.save_as(file)
            page.get_by_text("私人附件管理").click()
            page.locator("#filelist button").last.click()
            page.get_by_text("已儲存",exact=False).first.wait_for()
            page.set_input_files("#zip",file)
            page.click("#restore")
            page.get_by_text("已復原 1 筆",exact=False).first.wait_for()
            page.screenshot(path=".ai_cache/studio/mobile-security.png")
            page.get_by_text("本機密碼與其他裝置").click()
            page.fill("#current",password)
            page.click("#code")
            code=page.locator("#content pre").inner_text()
            page.click("#close")
            page.goto(base+"studio/reset.html")
            password=secrets.token_hex(12)
            page.fill("[name=email]",email)
            page.fill("[name=recovery]",code)
            page.fill("[name=password]",password)
            page.click("button")
            page.get_by_text("密碼已重設",exact=False).wait_for()
            assert api.get(base+"api/v1/profile",headers=headers).status==401
            enter("login")
            page.get_by_text("本機密碼與其他裝置").click()
            page.fill("#current",password)
            password=secrets.token_hex(12)
            page.fill("#new",password)
            page.click("#change")
            page.wait_for_url(base)
            enter("login")
            assert not errors,errors
            print("PASS privacy, reminders, backup, restore, recovery, password")
            browser.close()
    finally:
        server.should_exit=True
        thread.join(5)

