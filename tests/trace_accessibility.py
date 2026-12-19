"""Run on live 8000. Install axe-core in .ai_cache/access before use."""
from pathlib import Path
import json
import secrets
from playwright.sync_api import sync_playwright

url="http://127.0.0.1:8000/"
out=Path(".ai_cache/trace-access-dec20")
out.mkdir(exist_ok=True)
axe=Path(".ai_cache/access/node_modules/axe-core/axe.min.js")
failed=False


def audit(page, name):
    global failed
    page.add_script_tag(path=str(axe))
    result=page.evaluate("""async()=>{
      const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});
      return {passes:r.passes.map(v=>v.id),incomplete:r.incomplete.map(v=>v.id),
              violations:r.violations.map(v=>[v.id,v.nodes.map(n=>[n.target,n.failureSummary,n.html])])};
    }""")
    (out/(name+".json")).write_text(json.dumps(result,indent=2),"utf8")
    print(name,len(result["passes"]),str(result["violations"])[:380],flush=True)
    if result["violations"]:
        failed=True


with sync_playwright() as pw:
    for width,mode in [(390,"light"),(1280,"dark")]:
        browser=pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        page=browser.new_page(viewport={"width":width,"height":850},color_scheme=mode)
        page.goto(url)
        page.wait_for_function("!!document.querySelector('flt-semantics-placeholder')")
        page.evaluate("document.querySelector('flt-semantics-placeholder').click()")
        page.get_by_role("button",name="登入",exact=True).wait_for()
        audit(page,"login-"+mode)
        auth=page.context.request.post(url+"api/v1/auth/register",headers={"X-Trace-Web":"1"},
             data={"email":secrets.token_hex(10)+"@example.invalid","password":secrets.token_hex(12)})
        assert auth.ok
        page.goto(url)
        page.wait_for_function("!!document.querySelector('flt-semantics-placeholder')")
        page.evaluate("document.querySelector('flt-semantics-placeholder').click()")
        page.get_by_role("button",name="快速紀錄").first.wait_for()
        for i,label in enumerate(["首頁","日曆","歷程","探索","個人"]):
            if i:
                page.get_by_role("tab",name=label).first.click(timeout=6000)
                page.wait_for_timeout(650)
            audit(page,f"route-{i}-{mode}")
        page.goto(url+"studio/")
        page.locator("#allow_cloud").wait_for(state="attached")
        page.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.tagName")=="A"
        page.locator("#supplement").focus()
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.id")=="consent"
        page.keyboard.press("Space")
        assert page.is_checked("#consent")
        audit(page,"studio-"+mode)
        pairs=page.evaluate("""()=>{
          const sample=document.createElement("canvas").getContext("2d");
          function lum(css){
            sample.fillStyle=css;sample.fillRect(0,0,1,1);
            const c=[...sample.getImageData(0,0,1,1).data].slice(0,3).map(x=>x/255).map(
              x=>x<=.04045?x/12.92:Math.pow((x+.055)/1.055,2.4));
            return .2126*c[0]+.7152*c[1]+.0722*c[2]
          }
          const css=getComputedStyle(document.documentElement),res={};
          for(const fg of ['ink','sub','accent','control','focus']){
            for(const bg of ['panel','bg','mint']){
              const [lo,hi]=[fg,bg].map(v=>lum(css.getPropertyValue('--'+v))).sort((a,b)=>a-b);
              res[fg+'-'+bg]=(hi+.05)/(lo+.05)
            }
          }
          return res
        }""")
        (out/("contrast-"+mode+".json")).write_text(json.dumps(pairs,indent=2))
        for key,value in pairs.items():
            assert value>=(3 if key.startswith(("focus","control")) else 4.5),(key,value)
        page.context.grant_permissions(["notifications"],origin=url.rstrip("/"))
        page.click("#notify")
        page.wait_for_function("document.querySelector('#securityResult').textContent.match(/背景檢查|頁面提醒/)")
        page.click("#mute")
        page.get_by_text("已停止通知",exact=True).first.wait_for()
        assert page.evaluate("async()=> (await navigator.serviceWorker.getRegistration('/')).scope===location.origin+'/'")
        browser.close()
assert not failed
