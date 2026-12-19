"""Export the six reviewed real model paragraphs through the live studio."""
import json,secrets,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from docx import Document
import pymupdf

folder=Path(sys.argv[1])
data=json.loads((folder/"first.json").read_text("utf8"))
items={p["source"]:p for p in data["output"]["paragraphs"]}
assert set(items)==set(range(1,7))
titles=["圖書館志工服務","Python 自主學習","程式競賽與測試","溫室專題的團隊分工","循線機器人程式開發","Arduino 電子實作"]
assert "沒有得獎" in items[3]["text"] and "同學負責外殼" in items[4]["text"]
url="http://127.0.0.1:8000/"
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page()
    assert page.context.request.post(url+"api/v1/auth/register",headers={"X-Trace-Web":"1"},
       data=dict(email=secrets.token_hex(10)+"@example.invalid",password=secrets.token_hex(16))).ok
    page.goto(url+"studio/")
    page.get_by_text("已載入工作稿",exact=True).wait_for()
    page.fill("#title","從電路除錯到團隊實作")
    page.fill("#cover","六種學習經歷  /  合成案例\nOpenRouter · "+data["model"]+"\nAI 初稿經逐段核對，章節由編輯排列。")
    for index,i in enumerate([6,5,4,3,2,1]):
        page.locator("#chapters article input").nth(index).fill(titles[i-1])
        page.locator("#chapters article textarea").nth(index).fill(items[i]["text"])
    page.click("#add")
    page.locator("#chapters article input").last.fill("下一步與待補證據")
    page.locator("#chapters article textarea").last.fill("AI 建議，非招生規定\n"+"\n".join(a["suggestion"] for a in data["output"]["advice"])+"\n\n待補問題\n"+"\n".join(data["output"]["questions"]))
    page.fill("#margin","12")
    page.fill("#size","11")
    page.click("#save")
    for ext in ("pdf","docx"):
        with page.expect_download() as dl:page.click("#"+ext)
        dl.value.save_as(folder/("reviewed."+ext))
    with pymupdf.open(folder/"reviewed.pdf") as pdf:
        text="".join(p.get_text() for p in pdf)
        for p in pdf:p.get_pixmap(matrix=pymupdf.Matrix(.58,.58)).save(folder/f"reviewed-{p.number}.png")
    word="".join(p.text for p in Document(folder/"reviewed.docx").paragraphs)
    for item in items.values():
        assert "".join(item["text"].split()) in "".join(text.split()) and item["text"] in word
    print("reviewed six passages in both formats PASS")
    browser.close()
