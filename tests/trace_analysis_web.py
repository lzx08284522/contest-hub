"""Exercise the installed release with a new synthetic student. No external writes."""
import secrets
from pathlib import Path
from playwright.sync_api import sync_playwright

root="http://127.0.0.1:8000/"
out=Path(".ai_cache/analysis")
out.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
    page=browser.new_page(viewport={"width":1440,"height":980})
    page.set_default_timeout(6000)
    api=page.context.request
    def post(route,data):
        r=api.post(root+"api/v1/"+route,data=data,headers=headers)
        assert r.ok,(route,r.status)
        return r.json()
    headers={"X-Trace-Web":"1"}
    auth=post("auth/register",dict(email=secrets.token_hex(12)+"@example.invalid",password=secrets.token_hex(15)))
    headers["Authorization"]="Bearer "+auth["access_token"]
    for n,title in enumerate(["圖像分類","路徑搜尋"],1):
        project=post("projects",dict(title=title))
        rec=post("records",dict(title=title+"測試",draft=False,occurred_at=f"2026-0{n}-01T10:00:00+08:00",
                                 raw_text="測試紀錄，我學會了程式設計。",project_id=project["id"],tags=["程式設計","實作"]))
    post("goals",dict(university="國立虎尾科技大學",department="資訊工程系",admission_year=2027,channel="特殊選才"))
    def click(role,label):
        page.get_by_role(role,name=label).filter(visible=True).first.click()
        page.wait_for_timeout(600)
    def tree():
        return page.locator("body").aria_snapshot()
    page.goto(root)
    page.wait_for_function("!!document.querySelector('flt-semantics-placeholder')")
    page.evaluate("document.querySelector('flt-semantics-placeholder').click()")
    try:
        click("tab","個人")
        for label in ["能力成長紀錄","專案關聯圖","待補資料","科系對照"]:
            click("button",label)
        assert "CPE" in tree() and "佐證附件" in tree()
        page.screenshot(path=out/"insights.png")
        click("button","圖像分類測試")
        assert "原始紀錄" in tree()
        page.keyboard.press("Escape")
        page.wait_for_timeout(600)
        click("tab","歷程")
        page.get_by_role("button",name="路徑搜尋測試").get_by_role("button",name="Show menu").first.click(force=True)
        click("menuitem","整理原文與能力標籤")
        page.get_by_role("textbox",name="學習內容").click()
        page.wait_for_timeout(300)
        page.keyboard.press("Control+a")
        page.keyboard.insert_text("人工確認的程式設計筆記")
        page.wait_for_timeout(300)
        click("button","確認採用")
        check=api.get(root+"api/v1/records/"+rec["id"],headers=headers).json()
        assert check["learning"]=="人工確認的程式設計筆記" and check["raw_text"]==rec["raw_text"]
        click("button","匯出時間軸報告")
        click("button","全部專案")
        page.locator('[aria-label="路徑搜尋"]').last.click()
        page.wait_for_timeout(450)
        assert page.get_by_role("checkbox").count()==1
        click("button","學術")
        page.locator('[aria-label="創意"]').last.click()
        page.wait_for_timeout(500)
        page.get_by_role("checkbox").first.click()
        click("button","預覽報告內容")
        assert "人工確認的程式設計筆記" in tree()
        with page.expect_download(timeout=20000) as f:
            page.get_by_role("button",name="PDF",exact=True).click()
        f.value.save_as(out/"edited.pdf")
        import pymupdf
        with pymupdf.open(out/"edited.pdf") as pdf:
            text="".join(p.get_text() for p in pdf)
            assert "人工確認的程式設計筆記" in text and "圖像分類測試" not in text
        print("ANALYSIS PASS")
    except Exception:
        print(tree()[:1450])
        page.screenshot(path=out/"debug.png")
        raise
    finally:
        browser.close()

