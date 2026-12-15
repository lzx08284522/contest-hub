"""Recheck curated Trace activities without overwriting reviewed fields."""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import json
import re
import time

import requests
from crawler import HEADERS, TAIPEI_TZ, check_robots
from discovery.review import reviewed_evidence
from parsers.bundle import parse_bundle
from parsers.pdf_parser import extract_pdf_text

OUT = Path(".ai_cache/trace-watch")


def read(url):
    ok, _, delay = check_robots(url)
    if not ok:
        raise ValueError("robots")
    time.sleep(max(2,delay))
    with requests.get(url, headers=HEADERS, timeout=18, stream=True, allow_redirects=False) as r:
        if r.status_code != 200:
            raise ValueError("http_"+str(r.status_code))
        raw = r.raw.read(8000001, decode_content=True)
        if len(raw)>8000000:
            raise ValueError("size")
        return raw


def evaluate(row, text, old, today):
    compact = re.sub(r"\s+","",text)
    digest = sha256(compact.encode()).hexdigest()
    deadline = row.get("deadline")
    quote = row.get("eligibility_quote")
    proof = reviewed_evidence(row,text) if deadline else []
    eligible = bool(quote and quote in compact)
    changed = bool((row.get("source_digest") or old.get("digest",digest))!=digest or old.get("changed"))
    return dict(digest=digest,changed=changed,deadline_quotes=proof,eligibility_match=eligible,
                years=sorted(set(re.findall(r"(?:20\d\d|1\d\d)(?=學?年)",compact))),
                expired=deadline<today if deadline else None,
                review=changed or not eligible or (not proof and row.get("kind")!="resource") or not compact)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    state = OUT/"health.json"
    old = json.loads(state.read_text("utf8")) if state.exists() else {}
    today = datetime.now(TAIPEI_TZ).date().isoformat()
    results, cache = {}, {}
    for row in json.loads(Path("services/api/activities.json").read_text("utf-8-sig")):
        url, key = row["url"], str(row["id"])
        previous = old.get(key,{})
        if url not in cache:
            try:
                raw = read(url)
                body = extract_pdf_text(raw) if raw.startswith(b"%PDF-") else parse_bundle(raw,url,{})["text"]
                (OUT/(sha256(url.encode()).hexdigest()+".txt")).write_text("".join(body.split()),"utf8")
                cache[url] = (body,None)
            except Exception as exc:
                cache[url] = ("",str(exc)[:12] if isinstance(exc,ValueError) else type(exc).__name__)
        text,error = cache[url]
        if not text:
            info = dict(review=True,error=error or "empty",digest=previous.get("digest"),
                        failures=previous.get("failures",0)+1)
        else:
            info = evaluate(row,text,previous,today)
            info["failures"]=0
        results[key] = dict(info,url=url,title=row["title"],checked=today)
    for name,data in [("health",results),("review",[v for v in results.values() if v["review"]])]:
        temp = OUT/(name+".tmp")
        temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),"utf8")
        temp.replace(OUT/(name+".json"))
    print("sources",len(cache),"activities",len(results),"read",sum(not v["failures"] for v in results.values()),
          "review",sum(v["review"] for v in results.values()))


if __name__=="__main__":
    main()
