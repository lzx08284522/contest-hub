"""Review-only snapshot. Never convert an extracted row to a verified rule."""
import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

import pymupdf
from bs4 import BeautifulSoup
from crawler import TAIPEI_TZ
from discovery.admissions import SOURCE,parse
from discovery.classify_s42 import classify
from discovery.trace_watch import OUT,read

BASE="https://www.jctv.ntut.edu.tw/downloads/116/"
SOURCES={
    "s42.pdf":SOURCE,
    "skill116.pdf":BASE+"skill/116_more_rule.pdf",
    "apply116.pdf":BASE+"apply/ugcdrom/files/B03.pdf",
    "nttu.html":"https://enrl.nttu.edu.tw/p/404-1040-181634.php?Lang=zh-tw"
}


def skill(pdf):
    for page in pdf:
        text="".join(page.get_text().split())
        printed=re.search(r"116學年度四技二專技優甄審入學招生簡章(\d+)$",text)
        course=re.search(r"同分參酌順序(.{2,24}?大學)(.{2,45}?)評分項目",text)
        code=re.search(r"志願代碼(\d\d-\d{3})招生名額(\d+)",text)
        group=re.search(r"招生類別(\d\d.{1,10}?)性別要求",text)
        deadline=re.search(r"上傳暨繳費截止日期(116年\d+月\d+日\(.\)\d\d:\d\d)止",text)
        if not (printed and course and code and group and group[1][:2]==code[1][:2]):
            continue
        yield dict(school=course[1],department=course[2],year=2027,code=code[1],group=group[1],
                   page=page.number+1,printed=int(printed[1]),seats=int(code[2]),channel="技優甄審",
                   eligibility=None,review=[w for w in ("A.修課紀錄","B-1專題實作","C.多元表現","D-1多元表現綜整心得","D-2學習歷程自述","D-3其他有利審查資料") if w in text],
                   deadline=deadline[1] if deadline else None,
                   scoring="學習歷程備審資料審查100%" if "學習歷程備審資料審查100%" in text else None,
                   evidence=[course[0],code[0],group[0]],source=SOURCES["skill116.pdf"]+f"#page={page.number+1}")


def apply(pdf):
    for page in pdf:
        text="".join(page.get_text().split())
        printed=re.search(r"學校總表【以招生群（類）別分類】-一般組116學年度四技二專甄選入學招生簡章(\d+)$",text)
        if not printed:
            continue
        for block in page.get_text("blocks"):
            lines=[s.strip() for s in block[4].splitlines() if s.strip()]
            school=None
            for i,line in enumerate(lines):
                if re.fullmatch(r"[\u4e00-\u9fff]{3,16}大學",line):
                    school=line
                item=re.fullmatch(r"(\d{6})-(.+)",line)
                if not school or not item or i+5>=len(lines):
                    continue
                if not re.fullmatch(r"\d\d[\u4e00-\u9fff]{2,8}",lines[i+1]) or not all(n.isdigit() for n in lines[i+2:i+6]):
                    continue
                yield dict(school=school,department=item[2],year=2027,code=item[1],group=lines[i+1],
                           page=page.number+1,printed=int(printed[1]),seats=int(lines[i+2]),channel="四技二專甄選入學",
                           eligibility=None,review=None,deadline=None,scoring=None,
                           evidence=[school,*lines[i:i+6]],source=SOURCES["apply116.pdf"]+f"#page={page.number+1}")


def nttu(raw):
    soup=BeautifulSoup(raw.decode("utf8"),"html.parser")
    if "116申請入學" not in soup.get_text():
        return
    rows=soup.select("tr")
    headers=[c.get_text(strip=True) for c in rows[0].select("th,td")]
    if headers[1]!="招生名額" or headers[8]!="指定項目甄試日期":
        raise ValueError("layout changed")
    for tr in rows[1:]:
        cells=[c.get_text(strip=True) for c in tr.select("td")]
        if len(cells)!=13:
            continue
        match=re.fullmatch(r"國立臺東大學(.+)\((038\d{3})\)",cells[0])
        if match and cells[1].isdigit():
            yield dict(school="國立臺東大學",department=match[1],year=2027,code=match[2],group=cells[9],
                       page=None,printed=None,seats=int(cells[1]),channel="大學申請入學",
                       eligibility=None,review=None,exam=cells[8],scoring=None,
                       evidence=[cells[0],cells[1],cells[8]],source=SOURCES["nttu.html"])


def merge_rows(rows,known):
    unique={}
    for r in rows:
        key=(r["year"],r["channel"],r["code"],r.get("group"))
        r.setdefault("status","needs_review")
        if key in unique:
            unique[key].update(status="recheck",duplicate=True)
            continue
        unique[key]=r
        if key in known:
            reference=known[key]
            keys=("school","department","page","printed","source","seats","deadline","exam","scoring")
            if any(reference.get(k)!=r.get(k) for k in keys):
                r.update(status="recheck",issues=["partial_mismatch"])
            elif r["status"]=="needs_review":
                r["status"]="partial"
    return list(unique.values())


def batch(cached=False):
    OUT.mkdir(exist_ok=True,parents=True)
    report={"checked":datetime.now(TAIPEI_TZ).isoformat(),"sources":{}}
    for name,url in SOURCES.items():
        try:
            raw=(Path(".ai_cache")/name).read_bytes() if cached else read(url)
            if name=="nttu.html":
                rows=list(nttu(raw))
            else:
                with pymupdf.open(stream=raw,filetype="pdf") as pdf:
                    rows=list({"s42.pdf":parse,"skill116.pdf":skill,"apply116.pdf":apply}[name](pdf))
                    if name=="s42.pdf":
                        known=json.loads(Path("services/api/s42.json").read_text("utf8"))
                        labels=classify(rows,pdf,{r["code"]:r for r in known})
                        for row,label in zip(rows,labels):
                            row.update(status=label["status"],issues=label["issues"])
            if not rows:
                raise ValueError("no matches")
            published=json.loads(Path("services/api/admission_fields.json").read_text("utf8"))
            index={(r["year"],r["channel"],r["code"],r["group"]):r for r in published}
            rows=merge_rows(rows,index)
            found={(r["year"],r["channel"],r["code"],r.get("group")) for r in rows}
            missing=[key[2] for key,r in index.items() if r["source"].split("#")[0]==url and key not in found]
            if name=="s42.pdf":
                missing.extend(sorted(set(r["code"] for r in known)-set(r["code"] for r in rows)))
            report["sources"][name]=dict(url=url,missing_codes=missing,digest=hashlib.sha256(raw).hexdigest(),count=len(rows),
                                           schools=len({r["school"] for r in rows}),states=dict(Counter(r["status"] for r in rows)))
            temp=OUT/(name+".tmp")
            temp.write_text(json.dumps(rows,ensure_ascii=False,indent=2),"utf8")
            temp.replace(OUT/(name+".review.json"))
        except Exception as exc:
            report["sources"][name]=dict(url=url,error=type(exc).__name__)
        print(name,report["sources"][name].get("states","unavailable"))
    pending=[]
    for name,metadata in report["sources"].items():
        if "error" in metadata:
            pending.append(dict(file=name,reason=metadata["error"]))
            continue
        for code in metadata["missing_codes"]:
            pending.append(dict(file=name,code=code,reason="published_code_missing"))
        for r in json.loads((OUT/(name+".review.json")).read_text("utf8")):
            if r["status"]!="published":
                pending.append(dict(file=name,code=r["code"],school=r["school"],department=r["department"],
                                    page=r["page"],source=r["source"],reason=r["status"],issues=r.get("issues",[])))
    for filename,data in [("coverage",report),("admission-queue",pending)]:
        temp=OUT/(filename+".tmp")
        temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),"utf8")
        temp.replace(OUT/(filename+".json"))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--cached",action="store_true")
    batch(cli.parse_args().cached)
