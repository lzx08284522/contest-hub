"""Extract review candidates only. Page coordinates apply to the 116 S42 tables."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pymupdf
from discovery.trace_watch import read, OUT
from crawler import TAIPEI_TZ

SOURCE = "https://www.jctv.ntut.edu.tw/downloads/116/s42/116_s42_general_regulations2.pdf"


def parse(pdf):
    for page in pdf:
        text = "".join(page.get_text().split())
        name = re.search(r"同分參酌順序(.{2,18}?大學)(.{2,32}?)評分項目",text)
        code = re.search(r"志願代碼(\d{7})招生名額(\d+)名",text)
        printed = re.search(r"116學年度四技二專特殊選才入學聯合招生簡章(\d{2,4}?)116學",text)
        if not (name and code and printed and "招生組別技職特才及實驗教育組備審資料審查100%" in text):
            continue
        deadline = re.search(r"截止時間116[.](\d\d)[.](\d\d)\(.\)(\d\d:\d\d)",text)
        blocks = ["".join(b[4].split()) for b in page.get_text("blocks") if 97<b[0]<105 and 175<b[1]<260]
        yield dict(school=name[1],department=name[2],code=code[1],seats=int(code[2]),
                   year=2027,channel="四技二專特殊選才",page=page.number+1,printed=int(printed[1]),
                   source=SOURCE+"#page="+str(page.number+1),scoring="備審資料審查 100%",
                   eligibility_excerpt=blocks[0] if len(blocks)==1 else None,
                   upload_deadline=f"2027-{deadline[1]}-{deadline[2]}T{deadline[3]}:00+08:00" if deadline else None)


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    data=Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else read(SOURCE)
    with pymupdf.open(stream=data,filetype="pdf") as pdf:
        rows=list(parse(pdf))
    if not rows:
        raise ValueError("No matching tables")
    report=dict(checked=datetime.now(TAIPEI_TZ).isoformat(),status="review",rows=rows)
    (OUT/"admission-review.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf8")
    print(len(rows),"candidate pages")
