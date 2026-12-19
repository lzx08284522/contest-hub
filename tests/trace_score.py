"""Offline evidence checks. No judge model. Unknown values are never counted as passes."""
from pathlib import Path
import json,sys

cases=json.loads(Path("tests/trace_quality_cases.json").read_text("utf-8-sig"))
for path in map(Path,sys.argv[1:]):
    data=json.loads(path.read_text("utf8"))
    if data.get("state") in ("failed","cancelled","interrupted"):
        print(path,data["state"],"not scored")
        continue
    output=data["output"]
    for title,raw,answer,term,forbidden in cases:
        rows=[p for p in output["paragraphs"] if p["quote"] in raw and len(p["quote"])>=4]
        if not rows:
            print(title,"unmatched")
            continue
        text="".join(p["text"] for p in rows)
        print(title,"quote",len(rows),"term",term in text,"flagged",forbidden in text,
              "followup",any(term in q for q in output["questions"]))
