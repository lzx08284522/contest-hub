"""Live cold-start encrypted chapter roundtrip in a disposable browser context."""
from playwright.sync_api import sync_playwright
import secrets

url="http://127.0.0.1:8000/studio/"
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    ctx=browser.new_context()
    auth=ctx.request.post(url+"../api/v1/auth/register",headers={"X-Trace-Web":"1"},
        data=dict(email=secrets.token_hex(12)+"@example.invalid",password=secrets.token_hex(14)))
    assert auth.ok
    page=ctx.new_page()
    page.set_default_timeout(8000)
    page.goto(url)
    page.locator("#chapters textarea").first.fill("私人測試內容")
    page.click("#save")
    page.wait_for_function("document.querySelector('#status').textContent.includes('已儲存')")
    password=secrets.token_hex(14)
    page.fill("#vaultPass",password)
    page.click("#vaultSave")
    page.wait_for_timeout(1300)
    print(page.inner_text("#status"))
    assert page.evaluate("localStorage.getItem('trace-offline-v1')?.includes('私人測試內容')===false")
    page.close()
    ctx.set_offline(True)
    page=ctx.new_page()
    page.set_default_timeout(8000)
    page.goto(url)
    page.fill("#phrase","wrong")
    page.click("#unlock")
    page.get_by_text("密語錯誤",exact=False).wait_for()
    page.fill("#phrase",password)
    page.click("#unlock")
    field=page.locator("textarea").first
    assert field.input_value()=="私人測試內容"
    field.fill("重新連線同步內容")
    page.get_by_text("已加密儲存",exact=True).wait_for()
    ctx.set_offline(False)
    page.goto(url)
    page.on("dialog",lambda d:d.accept())
    page.fill("#vaultPass",password)
    page.click("#vaultSync")
    page.get_by_text("離線副本已同步",exact=True).wait_for()
    page.reload()
    assert page.locator("#chapters textarea").first.input_value()=="重新連線同步內容"
    assert page.evaluate("localStorage.getItem('trace-offline-v1')===null")
    print("offline cold unlock, wrong password, edit and sync PASS")
    browser.close()
