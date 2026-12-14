"""Local transcript and extractive suggestions. Only explicit confirmation changes a record."""
import io
import json
import re
import time
import wave
from functools import lru_cache
from threading import Lock
from uuid import UUID, uuid4

from fastapi import Depends, HTTPException
from pydantic import Field

from . import store
from .models import Input, Record, Text, Title

speech_lock=Lock()


class Suggestion(Input):
    learning: Text = ""
    tags: list[Title] = Field(default_factory=list,max_length=30)
    questions: list[Title] = Field(default_factory=list,max_length=6)


class Acceptance(Input):
    learning: Text
    tags: list[Title] = Field(default_factory=list,max_length=30)


@lru_cache(maxsize=1)
def model():
    from vosk import Model, SetLogLevel
    SetLogLevel(-1)
    import os
    return Model(os.path.relpath(store.ROOT/".ai_cache/vosk-model-small-cn-0.22"))


def transcribe(blob):
    from vosk import KaldiRecognizer
    from opencc import OpenCC
    with speech_lock, wave.open(io.BytesIO(blob)) as audio:
        if (audio.getnchannels(),audio.getsampwidth(),audio.getframerate())!=(1,2,16000):
            raise ValueError("unsupported_audio")
        engine=KaldiRecognizer(model(),16000)
        parts=[]
        while chunk:=audio.readframes(4000):
            if engine.AcceptWaveform(chunk):
                parts.append(json.loads(engine.Result())["text"])
        parts.append(json.loads(engine.FinalResult())["text"])
        return OpenCC("s2twp").convert("".join(parts).replace(" ",""))


def organize(record):
    raw=record["raw_text"].strip()
    sentences=[s.strip() for s in re.split("[。！？\\n]",raw) if s.strip()]
    selected=[s for s in sentences if any(k in s for k in ("學會","學習","完成","解決","發現"))]
    tags=[k for k in ("程式設計","團隊合作","資料分析","電路設計","溝通","研究","實作") if k in raw]
    questions=[q for field,q in (("problem","當時遇到什麼困難？"),("solution","你如何測試或修正？"),
                                 ("outcome","有哪些成果可以佐證？")) if not record[field]]
    return Suggestion(learning="。".join((selected or sentences)[:3]),
                      tags=list(dict.fromkeys(record["tags"]+tags))[:30],questions=questions)


def routes(router,identity,path):
    def create(owner,key,evidence=None):
        with store.connection(path) as db:
            source=store.find(db,owner,"records",str(key))
            blob=None
            if evidence:
                attachment=db.execute("""SELECT content FROM attachments WHERE owner=? AND id=?
                  AND record_id=? AND mime='audio/wav'""",(owner,str(evidence),str(key))).fetchone()
                if not attachment:
                    raise HTTPException(404,"找不到錄音")
                blob=attachment[0]
        job={"record_id":str(key),"input_snapshot":source,"evidence_id":str(evidence) if evidence else None,
             "model":"vosk-model-small-cn-0.22" if blob else "extractive-rules-v1",
             "state":"pending","created":time.time()}
        if blob:
            try:
                text=transcribe(blob)
                if not text:
                    raise ValueError("no_speech")
                result=Suggestion(learning=text,tags=source["tags"],questions=["請核對逐字稿，再確認採用。"])
            except Exception as exc:
                job.update(state="failed",error="轉錄失敗，已保留原始錄音。請確認本機模型及 16 kHz 單聲道 WAV。",code=type(exc).__name__)
        else:
            result=organize(source)
        if job["state"]=="pending":
            job["output"]=result.model_dump()
        with store.connection(path) as db:
            return store.save(db,owner,"ai_jobs",str(uuid4()),job)

    @router.post("/records/{key}/organize")
    def suggest(key:UUID,user=Depends(identity)):
        return create(user,key)

    @router.post("/records/{key}/transcribe/{evidence}")
    def speech(key:UUID,evidence:UUID,user=Depends(identity)):
        return create(user,key,evidence)

    @router.get("/ai/jobs/{key}")
    def inspect(key:UUID,user=Depends(identity)):
        with store.connection(path) as db:
            return store.find(db,user,"ai_jobs",str(key))

    @router.post("/ai/jobs/{key}/confirm")
    def confirm(key:UUID,data:Acceptance,user=Depends(identity)):
        with store.connection(path) as db:
            db.execute("BEGIN IMMEDIATE")
            job=store.find(db,user,"ai_jobs",str(key))
            source=store.find(db,user,"records",job["record_id"])
            if job["state"]!="pending" or source!=job["input_snapshot"]:
                raise HTTPException(409,"已處理或原始紀錄已變更，請重新整理")
            merged=Record.model_validate({**source,**data.model_dump()})
            result=store.save(db,user,"records",job["record_id"],merged.model_dump(mode="json"),True)
            job.update(state="accepted",accepted=data.model_dump(),confirmed=time.time())
            store.save(db,user,"ai_jobs",str(key),job)
            return result
