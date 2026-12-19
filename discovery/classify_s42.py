"""Recheck every candidate against the original PDF, never publish from this tool."""
from collections import Counter
from pathlib import Path
import json
import pymupdf
from discovery.admissions import OUT, parse


def classify(rows, source, published):
    counts=Counter(r["code"] for r in rows)
    matches={r["code"]:r for r in parse(source)}
    result=[]
    for r in rows:
        code=r["code"]
        page=source[r["page"]-1]
        raw="".join(page.get_text().split())
        issues=[]
        if counts[code]!=1 or matches.get(code)!=r:
            issues.append("duplicate_or_changed")
        if not r["eligibility_excerpt"] or r["eligibility_excerpt"] not in raw:
            issues.append("eligibility")
        review_raw="".join(source[r["review_page"]-1].get_text().split())
        if (not r["upload_deadline"] or not r["review_excerpt"] or r["review_excerpt"] not in review_raw
                or r["review_page"] not in (r["page"],r["page"]+1)):
            issues.append("review_or_time")
        if not all(x in raw for x in (r["school"]+r["department"],"招生名額"+str(r["seats"])+"名",code)):
            issues.append("identity")
        known=published.get(code)
        if known and any(known[k]!=v for k,v in r.items() if k not in {"eligibility_excerpt","review_page","review_excerpt"}):
            issues.append("published_mismatch")
        status="recheck" if issues else "published" if known else "needs_review"
        result.append(dict(code=code,page=r["page"],school=r["school"],department=r["department"],status=status,issues=issues))
    return result


if __name__=="__main__":
    candidates=json.loads((OUT/"admission-review.json").read_text("utf8"))["rows"]
    published=json.loads(Path("services/api/s42.json").read_text("utf8"))
    with pymupdf.open(".ai_cache/s42.pdf") as source:
        results=classify(candidates,source,{r["code"]:r for r in published})
    (OUT/"classification.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),"utf8")
    print(Counter(r["status"] for r in results))
