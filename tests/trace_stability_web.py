"""Local, synthetic Traditional Chinese OCR check. Does not call an LLM."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
import io
import secrets

url="http://127.0.0.1:8000/"
out=Path(".ai_cache/stability-live")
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
    page.locator("details").evaluate_all("els=>els.forEach(e=>e.open=true)")
    page.click("#checkFacts")
    page.locator("#content h4").nth(13).wait_for(timeout=6000)
    assert page.locator("#content h4").count()==14
    page.locator("#content button").first.click()
    assert "影像辨識測試" in page.input_value("#question")
    page.locator("#assets input[type=checkbox]").check()
    page.get_by_text("本機讀取文字",exact=True).click()
    page.get_by_text("校對後帶入 OCR 欄位",exact=True).click()
    assert page.input_value("#ocrText")==phrase
    page.select_option("#provider","free")
    page.check("#consent")
    page.uncheck("#sendImages")
    assert not page.is_checked("#consent")
    page.click("#availability")
    page.get_by_text("目錄宣告",exact=False).wait_for(timeout=12000)
    assert "gemma" in page.inner_text("#catalogModels")
    print("catalog, 14 fields, OCR, privacy PASS")
    assert len(page.locator("#extraRules a").all())==8
    page.fill("#chapters article:first-child textarea",phrase)
    page.click("#save")
    page.wait_for_function("document.querySelector('#status').textContent.includes('已儲存')")
    page.screenshot(path=out/"studio.png",full_page=True)
    print("quota",page.inner_text("#quota"))
    for ext in ("pdf","docx"):
        with page.expect_download() as download:
            page.click("#"+ext)
        download.value.save_as(out/("ocr-checked."+ext))
    import pymupdf
    from docx import Document
    with pymupdf.open(out/"ocr-checked.pdf") as pdf:
        assert phrase in "".join(p.get_text() for p in pdf)
        assert any(p.get_images() for p in pdf)
    word=Document(out/"ocr-checked.docx")
    assert len(word.inline_shapes)==1 and phrase in "".join(p.text for p in word.paragraphs)
    print("OCR text + photo preserved in PDF and DOCX PASS")
    browser.close()
