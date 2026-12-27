"""Local, synthetic Traditional Chinese OCR check. Does not call an LLM."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
import io
import secrets

url="http://127.0.0.1:8000/"
out=Path(".ai_cache/studio")
out.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport={"width":390,"height":844})
    api=page.context.request
    auth=api.post(url+"api/v1/auth/register",headers={"X-Trace-Web":"1"},data={
        "email":secrets.token_hex(10)+"@example.invalid","password":secrets.token_hex(12)})
    assert auth.ok
    headers={"Authorization":"Bearer "+auth.json()["access_token"]}
    r=api.post(url+"api/v1/records",headers=headers,data={"title":"影像辨識測試","occurred_at":"2026-04-03T15:00:00Z"})
    image=Image.new('RGB',(960,230),'white')
    phrase="學習歷程測試"
    ImageDraw.Draw(image).text((80,52),phrase,font=ImageFont.truetype("C:/Windows/Fonts/msjh.ttc",90),fill='black')
    raw=io.BytesIO()
    image.save(raw,'PNG')
    eid=api.post(url+"api/v1/records/"+r.json()["id"]+"/evidence",headers=headers,
                 multipart={"file":{"name":"test.png","mimeType":"image/png","buffer":raw.getvalue()}})
    assert eid.ok
    page.goto(url+"studio/")
    page.get_by_text("已載入工作稿",exact=True).wait_for()
    page.click("#choose")
    page.locator("#assets input[type=checkbox]").check()
    page.get_by_text("本機讀取文字",exact=True).click()
    result=page.locator("#content textarea").input_value()
    print("sample",phrase,"detected",result,flush=True)
    page.screenshot(path=out/"ocr.png")
    assert result.strip()
    page.locator("#content textarea").fill(phrase+"（人工核對）")
    page.get_by_text("確認加入章節",exact=True).click()
    assert "人工核對" in page.locator("#chapters textarea").first.input_value()
    page.click("#save")
    page.get_by_text("已儲存",exact=False).first.wait_for()
    page.locator("summary").filter(has_text="AI 初稿").click()
    page.select_option("#provider","free")
    quota=page.locator("#quota").inner_text()
    assert "未設定" in quota or "今日尚可呼叫" in quota
    page.click("#generate")
    page.wait_for_function("document.querySelector('#status').textContent.includes('確認本次傳送')")
    page.check("#consent")
    page.fill("#supplement","我核對了圖片文字")
    assert not page.is_checked("#consent")
    page.check("#consent")
    page.click("#generate")
    page.wait_for_function("(/模型尚未設定|沒有可用路由|上限|限流|失敗/).test(document.querySelector('#status').textContent)",timeout=90000)
    assert "人工核對" in page.locator("#chapters textarea").first.input_value()
    import pymupdf
    from docx import Document
    for ext in ("pdf","docx"):
        with page.expect_download() as download:
            page.click("#"+ext)
        target=out/("source-check."+ext)
        download.value.save_as(target)
        if ext=="pdf":
            with pymupdf.open(target) as pdf:
                assert "人工核對" in "".join(p.get_text() for p in pdf)
                assert any(p.get_images() for p in pdf)
                for i,p in enumerate(pdf):
                    p.get_pixmap(matrix=pymupdf.Matrix(.5,.5)).save(out/f"source-check-{i}.png")
        else:
            doc=Document(target)
            assert "人工核對" in "".join(p.text for p in doc.paragraphs) and len(doc.inline_shapes)==1
    print("Exports after unavailable provider PASS")
    print("OCR review + consent guard PASS")
    browser.close()

