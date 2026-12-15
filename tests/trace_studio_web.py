"""Local 8000 acceptance; all examples are labelled as fictional exercises."""
import io
import json
import secrets
import time
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
from docx import Document
import pymupdf

base="http://127.0.0.1:8000/"
out=Path(".ai_cache/studio")
out.mkdir(exist_ok=True)
cases=[
("電路課的亮度觀察","電阻如何改變發光二極體的亮度","換元件前先記錄接線與方向","環境光不同，照片無法直接比較","固定光源與取景位置後重新整理照片","同一條件下的接線與亮度比較表","補上量測方法及不確定性"),
("校園樹葉分類","葉緣是否適合做為第一個分類依據","採集葉形特徵並繪製索引","有些葉片破損，容易被當作鋸齒","加註破損並用葉脈輔助觀察","附有例外情況的葉片索引","納入不同季節的新葉"),
("從零學習網頁排版","手機上為什麼會出現橫向捲動","以閱讀頁面練習彈性排版","固定寬度圖片超出欄位","改用相對寬度並測試長標題","桌面與手機版面對照","檢查鍵盤導覽順序"),
("英語短講練習","如何讓段落轉折更清楚","逐段錄音並標記停頓","逐字背誦讓語速忽快忽慢","用關鍵詞提示卡取代完整稿","附有停頓標記的短講稿","請聽眾摘要重點以檢查理解"),
("智慧盆栽紀錄器","如何區分感測偏移與土壤變乾","繪製資料收集流程並檢查樣本","重插探頭時讀值不一致","在容器標記位置與深度","感測紀錄格式及異常檢查表","延長觀察並比對澆水紀錄"),
("無障礙校園導覽","如何讓新生找到無階梯動線","記錄入口、斜坡與轉彎地標","平面圖無法表達入口高低差","補上方向箭頭及現場文字說明","無階梯路徑的導覽草圖","邀請實際使用者走查"),
("機器人社循線練習","轉角時如何判斷循線失敗的原因","整理控制流程及轉向紀錄","只看終點無法找到偏離位置","逐段標示偏離方向與起始位置","分段測試與問題對照表","加入不同表面材質的測試"),
("辯論社資料查證","論點如何回到可核對的原始資料","整理引文與出處並比對上下文","相似數字使用不同分母","將母體與年份分欄整理","列出來源及適用範圍的論證卡","反查持相反觀點的材料"),
("圖書館服務觀察","初次借書的人會在哪一步停下來","以流程圖整理借還書說明","專有名詞讓讀者難以辨識操作順序","改以動詞開始每個步驟","借還書指引初稿","蒐集匿名回饋後再次修訂"),
("社區環境走讀","如何讓路線記錄對下一位志工有用","沿途標示地標與需注意的路段","只有地名，難以定位轉彎處","加入行進方向與可見標誌","社區走讀交接圖","在不同時段重新走查")]
metrics=[]
with sync_playwright() as pw:
    for idx,(title,question,action,problem,solution,outcome,later) in enumerate(cases):
        if idx==5:
            time.sleep(max(0,62-(time.monotonic()-window)))
        if idx==0:
            window=time.monotonic()
        if idx%5==0:
            browser=pw.chromium.launch(channel="msedge" if idx else None)
            page=browser.new_page(viewport={"width":1420,"height":1000})
            page.set_default_timeout(10000)
            client=page.context.request
            headers={"X-Trace-Web":"1"}
            def post(path,data):
                r=client.post(base+"api/v1/"+path,data=data,headers=headers)
                assert r.ok,(path,r.status)
                return r.json()
            auth=post("auth/register",dict(email=secrets.token_hex(10)+"@example.invalid",password=secrets.token_hex(14)))
            headers["Authorization"]="Bearer "+auth["access_token"]
        project=post("projects",dict(title=title))
        for phase in range(2):
            row=post("records",dict(title=title+("｜修訂" if phase else "｜觀察"),draft=False,
                occurred_at=f"2026-04-0{phase+1}T12:00:00+08:00",project_id=project["id"],
                motivation="" if phase else "我想釐清："+question+"？",objective="" if phase else "我希望留下可重複檢查的紀錄，讓讀者理解我如何判斷需要調整的地方。",
                contribution="" if phase else "我負責"+action+"。",raw_text="我先寫下預期，再逐步核對實際狀況。" if not phase else "比對前一版後，我決定"+solution+"。",
                problem=problem+"。" if not phase else "",solution=solution+"。" if phase else "",
                outcome="整理成"+outcome+"。這份成果呈現我的嘗試，尚未證明它適合所有情境。" if phase else "",
                reflection="我原先忽略了「"+problem+"」這個限制。下次會"+later+"，並保留失敗的版本作為比較。" if phase else ""))
        im=Image.new("RGB",(940,360),"#e3f4ee")
        draw=ImageDraw.Draw(im)
        for y,line in enumerate([title+"  /  合成練習圖","觀察　"+problem,"調整　"+solution,"成果　"+outcome]):
            draw.text((35,30+y*78),line,font=ImageFont.truetype("C:/Windows/Fonts/msjh.ttc",30),fill="#104438")
        buf=io.BytesIO();im.save(buf,"PNG")
        for filename,kind,content in [("diagram.png","image/png",buf.getvalue()),("notes.txt","text/plain",action.encode())]:
            r=client.post(base+"api/v1/records/"+row["id"]+"/evidence",headers=headers,
                          multipart={"file":{"name":filename,"mimeType":kind,"buffer":content}})
            assert r.ok
        t=time.monotonic()
        page.goto(base+"studio/")
        page.get_by_text("已載入工作稿",exact=True).wait_for()
        load=time.monotonic()-t
        page.on("dialog",lambda dialog:dialog.accept()) if idx%5==0 else None
        page.select_option("#project",project["id"])
        page.fill("#start","2026-04-01");page.fill("#end","2026-04-02")
        page.click("#choose")
        assert page.locator("#records input:checked").count()==2
        page.select_option("#template",index=idx//2)
        page.fill("#title",title)
        page.fill("#cover","Trace. 作品示例　｜　合成練習，並非學生實際經歷\n"+question+"？")
        page.click("#outline")
        page.click("#add")
        page.locator("article").last.get_by_text("上移").click()
        page.locator("article").nth(5).get_by_text("下移").click()
        page.locator("article").last.get_by_text("刪除章節").click()
        for j in range(2):
            page.locator("#assets input[type=checkbox]").nth(j).check()
            page.locator("#assets input:not([type=checkbox])").nth(j).fill(["流程圖","實作筆記"][j])
        page.select_option("#columns",str(1+idx%2))
        page.fill("#margin",str(15+idx%4))
        page.fill("#size",str(11+idx%3))
        page.select_option("#font",index=idx%2)
        page.click("#save")
        page.get_by_text("已儲存",exact=False).first.wait_for()
        if idx%5==0:
            page.reload()
            page.get_by_text("已載入工作稿",exact=True).wait_for()
            assert page.input_value("#title")==title
            page.screenshot(path=out/f"editor-{idx}.png")
            page.context.set_offline(True)
            page.fill("#cover",page.input_value("#cover")+"\n修訂版")
            page.get_by_text("已離線加密暫存").wait_for()
            page.context.set_offline(False)
            page.get_by_text("已儲存",exact=False).first.wait_for()
            page.click("#preview")
            page.locator("iframe").wait_for(timeout=30000)
            page.click("#close")
        for ext in ("pdf","docx"):
            started=time.monotonic()
            with page.expect_download(timeout=35000) as dl:
                page.click("#"+ext)
            file=out/f"{idx+1:02d}.{ext}"
            dl.value.save_as(file)
            metrics.append([idx+1,ext,round(load,3),round(time.monotonic()-started,3)])
            if ext=="pdf":
                with pymupdf.open(file) as pdf:
                    text="".join(p.get_text() for p in pdf)
                    assert len(pdf)>=2 and any(p.get_images() for p in pdf)
                    for p in pdf:
                        assert p.get_text().strip()
                        p.get_pixmap().save(out/f"{idx+1:02d}-p{p.number+1}.png")
            else:
                word=Document(file)
                text="".join(p.text for p in word.paragraphs)
                assert len(word.inline_shapes)==1 and word.tables
            assert all(v in "".join(text.split()) for v in [title,question,outcome,"目錄","合成練習"])
        print("PASS",idx+1,title,flush=True)
        (out/"timings.json").write_text(json.dumps(metrics))
        if idx%5==4:
            browser.close()

