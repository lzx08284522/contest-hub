"""Explicit synthetic-only live QA via the actual studio. No production accounts."""
import io,json,os,secrets
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw
from docx import Document
import pymupdf

url="http://127.0.0.1:8000/"
assert os.getenv("TRACE_QUALITY_CONSENT")=="synthetic-only"
out=Path(".ai_cache/live-ai")/secrets.token_hex(4)
out.mkdir(parents=True)
print(out,flush=True)
samples=[
 ("Arduino 電子實作","我用 Arduino 接 LED，燈沒有亮。我檢查極性，調換接腳後燈亮了。"),
 ("機器人程式開發","我修改循線機器人的轉向條件，減少彎道偏離。"),
 ("專題製作","我在溫室專題中整理溫度紀錄，同學負責外殼。"),
 ("競賽經歷","我參加校內程式競賽，負責測試邊界案例，沒有得獎。"),
 ("自主學習","我自學 Python，將筆記改成練習題。"),
 ("志工服務","我在圖書館當志工，協助讀者使用查詢系統。")]
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page()
    api=page.context.request
    headers={"X-Trace-Web":"1"}
    def post(route,data=None,file=None):
        kw={"multipart":{"file":file}} if file else {"data":data}
        r=api.post(url+"api/v1/"+route,headers=headers,timeout=60000,**kw)
        assert r.ok,(route,r.status)
        return r.json()
    auth=post("auth/register",dict(email=secrets.token_hex(12)+"@example.invalid",password=secrets.token_hex(14)))
    headers["Authorization"]="Bearer "+auth["access_token"]
    for i,(title,body) in enumerate(samples):
        row=post("records",dict(title=title,raw_text=body,draft=False,occurred_at=f"2026-11-0{i+1}T08:00:00Z"))
        if i==0:base="records/"+row["id"]
    def attach(name,mime,data):
        return post(base+"/evidence",file={"name":name,"mimeType":mime,"buffer":data})["id"]
    wav=attach("sample.wav","audio/wav",Path(".ai_cache/speech-test.wav").read_bytes())
    job=post(base+"/transcribe/"+wav)
    transcript=job["output"]["learning"]
    print("Vosk",transcript,flush=True)
    post("ai/jobs/"+job["id"]+"/confirm",dict(learning=transcript.replace("城市設計","程式設計"),tags=[]))
    img=Image.new("RGB",(480,300),"white")
    d=ImageDraw.Draw(img)
    d.rectangle((35,50,160,175),fill="red")
    d.ellipse((280,50,405,175),fill="blue")
    buf=io.BytesIO()
    img.save(buf,"JPEG")
    attach("diagram.jpg","image/jpeg",buf.getvalue())
    attach("note.txt","text/plain","我使用萬用電表確認接線。".encode())
    post("goals",dict(university="國立臺北科技大學",department="資訊工程系",channel="四技二專特殊選才",admission_year=2027))
    page.goto(url+"studio/")
    page.locator("#allow_cloud").wait_for(state="attached")
    page.locator("#settings details").evaluate_all("els=>els.forEach(e=>e.open=true)")
    page.check("#allow_cloud")
    with page.expect_response("**/privacy") as privacy:page.click("#privacy")
    assert privacy.value.ok
    followup=os.getenv("TRACE_REVISE")
    if followup:
        original=json.loads(Path(followup).read_text("utf8"))["output"]
        assert "Python" in original["questions"][0]
        page.locator("#chapters textarea").first.fill("\n".join(p["text"] for p in original["paragraphs"]))
    page.click("#choose")
    page.locator("details").evaluate_all("els=>els.forEach(e=>e.open=true)")
    page.locator("#assets label").filter(has_text="plain").locator("input").check()
    if os.getenv("TRACE_TEST_IMAGE")=="yes":
        page.locator("#assets label").filter(has_text="jpeg").locator("input").check()
    page.select_option("#provider","free")
    print(page.inner_text("#quota"),flush=True)
    assert "未設定" not in page.inner_text("#quota")
    page.select_option("#aiGoal",index=1)
    page.click("#generate")
    page.wait_for_function("document.querySelector('#status').textContent.includes('確認本次傳送')")
    for stage in (["revised"] if followup else ["first","revised"]):
        if stage=="revised":
            page.click("#clear")
            page.locator("#records label").filter(has_text="自主學習").locator("input").check()
            page.fill("#supplement","我自學 Python 時常忘記語法。我把筆記改成練習題，每次練習後核對答案。")
        page.check("#consent")
        with page.expect_response(lambda r:r.url.endswith("/compose") and r.request.method=="POST",timeout=600000) as response:
            page.click("#generate")
        r=response.value
        print(stage,r.status,flush=True)
        result=r.json()
        (out/(stage+".json")).write_text(json.dumps(result,ensure_ascii=False,indent=2),"utf8")
        if not r.ok:
            print(result.get("error",{}).get("message"))
            raise RuntimeError("generation failed")
        for _ in range(200):
            result=api.get(url+"api/v1/compose/"+result["id"],headers=headers).json()
            if result["state"] not in ("queued","running","waiting"):
                break
            page.wait_for_timeout(3000)
        (out/(stage+".json")).write_text(json.dumps(result,ensure_ascii=False,indent=2),"utf8")
        assert result["state"]=="pending",result["message"]
        page.click("#refreshJobs")
        page.get_by_text("核對完整初稿",exact=True).first.click()
        proposal=result["output"]
        print(result["model"],len(proposal["paragraphs"]),proposal["observations"],proposal["questions"],flush=True)
        page.locator("#modal").wait_for()
        page.screenshot(path=out/(stage+".png"))
        if stage=="first":
            page.click("#close")
    page.get_by_text("核對後加入草稿",exact=True).click()
    page.locator("#modal").wait_for(state="hidden")
    page.click("#save")
    for ext in ("pdf","docx"):
        with page.expect_download() as dl:page.click("#"+ext)
        dl.value.save_as(out/("portfolio."+ext))
    with pymupdf.open(out/"portfolio.pdf") as pdf:
        text="".join(p.get_text() for p in pdf)
        for p in pdf:p.get_pixmap(matrix=pymupdf.Matrix(.6,.6)).save(out/f"{p.number}.png")
    word="".join(p.text for p in Document(out/"portfolio.docx").paragraphs)
    for p in proposal["paragraphs"]:
        assert "".join(p["text"].split()) in "".join(text.split()) and p["text"] in word
    print("export content PASS")
    browser.close()
