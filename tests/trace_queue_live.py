"""Opt-in. At most six calls from the real app, synthetic-only."""
import json,io,os,secrets,time
from pathlib import Path
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright

if os.getenv("TRACE_QUALITY_CONSENT")!="synthetic-only":
    raise SystemExit("Synthetic consent required")
cases=json.loads(Path("tests/trace_quality_cases.json").read_text("utf-8-sig"))
out=Path(".ai_cache/queue-live")/secrets.token_hex(4)
out.mkdir(parents=True)
print(out)
root="http://127.0.0.1:8000/"
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page()
    client=page.context.request
    headers={"X-Trace-Web":"1"}
    def post(path,**kw):
        r=client.post(root+"api/v1/"+path,headers=headers,**kw)
        assert r.ok,(path,r.status)
        return r.json()
    auth=post("auth/register",data=dict(email=secrets.token_hex(12)+"@example.invalid",password=secrets.token_hex(14)))
    headers["Authorization"]="Bearer "+auth["access_token"]
    title,source,answer,term,forbidden=cases[1]
    row=post("records",data=dict(title=title,raw_text=source,draft=False,occurred_at="2026-11-01T08:00:00Z"))
    img=Image.new("RGB",(480,300),"white")
    d=ImageDraw.Draw(img)
    d.rectangle((35,50,160,175),fill="red")
    d.ellipse((280,50,405,175),fill="blue")
    buf=io.BytesIO()
    img.save(buf,"JPEG")
    post("records/"+row["id"]+"/evidence",multipart={"file":{"name":"diagram.jpg","mimeType":"image/jpeg","buffer":buf.getvalue()}})
    page.goto(root+"studio/")
    page.locator("#allow_cloud").wait_for(state="attached")
    page.locator("details").evaluate_all("els=>els.forEach(e=>e.open=true)")
    page.check("#allow_cloud")
    with page.expect_response("**/privacy") as p:page.click("#privacy")
    assert p.value.ok
    page.click("#choose")
    page.select_option("#provider","free")
    page.select_option("#tries","2")
    assert client.get(root+"api/v1/providers",headers=headers).json()["free"]["remaining"]>0
    def task_details(uid):
        r=client.get(root+"api/v1/compose/"+uid,headers=headers)
        assert r.ok,r.status
        return r.json()
    question="檢查極性後，你學到什麼？下次會怎麼改進？"
    for stage in ("answer","vision","draft"):
        if not client.get(root+"api/v1/providers",headers=headers).json()["free"]["remaining"]:
            print("quota exhausted")
            break
        if stage=="draft":
            page.locator("#assets input[type=checkbox]").uncheck()
            page.fill("#question","")
            page.fill("#supplement","")
        if stage=="answer":
            page.fill("#question",question)
            page.fill("#supplement",answer)
        if stage=="vision":
            page.fill("#question","")
            page.fill("#supplement","")
            page.locator("#assets input[type=checkbox]").check()
        page.check("#consent")
        with page.expect_response(lambda r:r.url.endswith("/compose") and r.request.method=="POST") as r:
            page.click("#generate")
        assert r.value.status==202,r.value.status
        uid=r.value.json()["id"]
        for _ in range(155):
            task=task_details(uid)
            if task["state"] not in ("queued","running","waiting"):break
            page.wait_for_timeout(3000)
        (out/(stage+".json")).write_text(json.dumps(task,ensure_ascii=False,indent=2),"utf8")
        print(stage,task["state"],task["message"],task["model"])
        if task["state"]!="pending":
            assert task["state"] in ("failed","interrupted")
            continue
        output=task["output"]
        page.click("#refreshJobs")
        page.locator("#jobs article").first.get_by_text("核對完整初稿",exact=True).click()
        page.screenshot(path=out/(stage+".png"))
        if stage=="draft" and output["questions"]:
            question=output["questions"][0]
        if stage=="vision":
            print(output["observations"])
            visual="".join(output["observations"])
            print("shape and color",all(t in visual for t in ["紅","藍","圓","方"]))
        if stage=="answer":
            texts="".join(p["text"] for p in output["paragraphs"])
            if term in texts and forbidden not in texts and "電路圖" in texts:
                page.get_by_text("核對後加入草稿",exact=True).click()
                page.locator("#modal").wait_for(state="hidden")
                page.click("#save")
                for ext in ("pdf","docx"):
                    with page.expect_download() as dl:page.click("#"+ext)
                    dl.value.save_as(out/("revised."+ext))
                continue
        page.click("#close")
    for stage in ("answer","vision","draft"):
        record=out/(stage+".json")
        if not record.exists() or json.loads(record.read_text("utf8"))["state"]!="pending":
            print("NOT ACCEPTED",stage)
    browser.close()
