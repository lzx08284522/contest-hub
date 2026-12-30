"""Private evidence and on-demand export. No cross-user filenames or shared download URLs."""
import hashlib
import io
import json
import tempfile
import wave
from pathlib import Path
from datetime import datetime
from export import TAIPEI_TZ
from uuid import UUID, uuid4
from zipfile import ZipFile, ZIP_DEFLATED

from fastapi import Depends, HTTPException, Response, UploadFile
from fastapi.security import HTTPBearer
from portfolio import optimize_image, render_html_to_pdf, render_portfolio_html

from . import store
from .cloud_storage import SupabaseStorage
from .models import Selection

DOCX="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
LIMIT=10*1024*1024
EXT={"image/jpeg":"jpg","audio/wav":"wav","text/plain":"txt","application/pdf":"pdf",DOCX:"docx"}


def validate(content,filename):
    ext=Path(filename).suffix.lower()
    if not content or len(content)>LIMIT:
        raise HTTPException(413,"附件長度不符")
    try:
        if ext in (".jpg",".jpeg",".png",".webp"):
            return optimize_image(content)
        if ext==".txt":
            if b"\x00" not in content:
                content.decode("utf8")
                return content,"text/plain"
        if ext==".wav":
            with wave.open(io.BytesIO(content)) as sound:
                if (sound.getnchannels() in (1,2) and 0<sound.getnframes()<=sound.getframerate()*600
                        and sound.getnframes()*sound.getsampwidth()*sound.getnchannels()<=len(content)):
                    return content,"audio/wav"
        if ext==".pdf" and content.startswith(b"%PDF-"):
            import pymupdf
            with pymupdf.open(stream=content,filetype="pdf") as doc:
                if not doc.needs_pass and 0<len(doc)<=200:
                    return content,"application/pdf"
        if ext==".docx":
            with ZipFile(io.BytesIO(content)) as archive:
                if (len(archive.infolist())<500 and sum(f.file_size for f in archive.infolist())<=25*1024*1024
                        and "word/document.xml" in archive.namelist() and "[Content_Types].xml" in archive.namelist()
                        and not any("vbaproject" in n.lower() for n in archive.namelist())):
                    from docx import Document
                    Document(io.BytesIO(content))
                    return content,DOCX
    except Exception:
        pass
    raise HTTPException(422,"附件格式無效，請選擇靜態照片、PDF、DOCX、UTF-8 文字或 WAV 錄音")


def download(content,mime,name):
    return Response(content,media_type=mime,headers={"Content-Disposition":f'attachment; filename="{name}"'})


def report(selection,rows,photos):
    fields=[("raw_text","原始紀錄"),("motivation","學習動機"),("objective","目標"),("contribution","個人分工"),("learning","學習內容"),("problem","遇到的問題"),
            ("solution","解決方法"),("outcome","成果"),("reflection","反思")]
    sections=[]
    for row in rows:
        when=datetime.fromisoformat(row["occurred_at"]).astimezone(TAIPEI_TZ)
        sections.append(row["title"]+" · "+when.strftime("%Y-%m-%d %H:%M"))
        sections.extend(label+"　"+row[key] for key,label in fields if row.get(key))
        if row.get("tags"):
            sections.append("能力標籤　"+"、".join(row["tags"]))
    if selection.format=="docx":
        from docx import Document
        from docx.shared import Inches
        document=Document()
        document.add_heading(selection.title,0)
        for line in sections:
            document.add_paragraph(line)
        for photo in photos:
            document.add_picture(io.BytesIO(photo["bytes"]),width=Inches(4))
            document.add_paragraph(photo["caption"])
        out=io.BytesIO()
        document.save(out)
        return download(out.getvalue(),DOCX,"trace.docx")
    html=render_portfolio_html(dict(title=selection.title,subtitle="學習時間軸",process="\n".join(sections)),
                               photos=photos,style=selection.style)
    html=html.replace("<h2>二、活動過程與實作","<h2>一、活動過程與實作").replace(
        "<h2>五、活動照片紀錄","<h2>二、活動照片紀錄")
    css = """
      section {break-inside:auto}
      h2 {break-after:avoid}
      body {overflow-wrap:anywhere}
      p {white-space:pre-wrap;orphans:3;widows:3}
      .photo-card img {object-fit:contain}
    """
    if selection.style == "creative":
        css += ".cover{background:#075649} h2{color:#964109;border-color:#ecad51} body{background:white}"
    html=html.replace("</head>","<style>"+css+"</style></head>")
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/"trace.pdf"
        info=render_html_to_pdf(html,path,title=selection.title)
        if info["renderer"]!="playwright_chromium":
            raise HTTPException(503,"Chromium 尚未就緒，請改用 DOCX")
        return download(path.read_bytes(),"application/pdf","trace.pdf")


def routes(router,identity,path,backend):
    def cloud(token):
        if backend != "supabase":
            raise HTTPException(500, "雲端附件儲存未啟用")
        return SupabaseStorage(token.credentials)

    @router.post("/records/{key}/evidence",status_code=201)
    def attach(key:UUID,file:UploadFile,user=Depends(identity),token=Depends(HTTPBearer())):
        data,mime=validate(file.file.read(LIMIT+1),file.filename or "")
        uid=str(uuid4())
        object_path=f"{user}/records/{key}/{uid}.{EXT[mime]}"
        if backend == "supabase":
            with store.connection(path) as db:
                store.find(db,user,"records",str(key))
            cloud(token).put(object_path,data,mime)
            with store.connection(path) as db:
                db.execute("INSERT INTO attachments(owner,record_id,id,mime,content,object_path) VALUES(?,?,?,?,?,?)",
                           (user,str(key),uid,mime,None,object_path))
            return {"id":uid,"mime":mime,"size":len(data)}
        with store.connection(path) as db:
            store.find(db,user,"records",str(key))
            db.execute("BEGIN IMMEDIATE")
            store.find(db,user,"records",str(key))
            size=db.execute("SELECT coalesce(sum(length(content)),0) FROM attachments WHERE owner=?",(user,)).fetchone()[0]
            if size+len(data)>100*1024*1024:
                raise HTTPException(413,"個人附件空間已滿")
            uid=str(uuid4())
            db.execute("INSERT INTO attachments(owner,record_id,id,mime,content) VALUES(?,?,?,?,?)",
                       (user,str(key),uid,mime,data))
            return {"id":uid,"mime":mime,"size":len(data)}

    @router.get("/records/{key}/evidence")
    def evidence(key:UUID,user=Depends(identity)):
        with store.connection(path) as db:
            store.find(db,user,"records",str(key))
            return [dict(r) for r in db.execute(
                "SELECT id,mime,length(content) size FROM attachments WHERE owner=? AND record_id=?",
                (user,str(key)))]

    @router.get("/evidence/{key}")
    def read(key:UUID,user=Depends(identity),token=Depends(HTTPBearer())):
        with store.connection(path) as db:
            r=db.execute("SELECT mime,content FROM attachments WHERE owner=? AND id=?",(user,str(key))).fetchone()
            if not r:
                raise HTTPException(404,"找不到附件")
            if backend == "supabase":
                meta=db.execute("SELECT object_path,mime FROM attachments WHERE owner=? AND id=?",(user,str(key))).fetchone()
                if not meta or not meta["object_path"]:
                    raise HTTPException(404,"找不到附件")
                return download(cloud(token).get(meta["object_path"]),meta["mime"],f"trace-{key}.{EXT[meta['mime']]}")
            return download(r["content"],r["mime"],f"trace-{key}.{EXT[r['mime']]}")

    @router.delete("/evidence/{key}",status_code=204)
    def delete(key:UUID,user=Depends(identity),token=Depends(HTTPBearer())):
        with store.connection(path) as db:
            row=db.execute("SELECT object_path FROM attachments WHERE owner=? AND id=?",(user,str(key))).fetchone()
            if not row:
                raise HTTPException(404,"找不到附件")
            if backend == "supabase" and row["object_path"]:
                cloud(token).delete(row["object_path"])
            if not db.execute("DELETE FROM attachments WHERE owner=? AND id=?",(user,str(key))).rowcount:
                raise HTTPException(404,"找不到附件")
        return Response(status_code=204)

    @router.post("/exports")
    def export(data:Selection,user=Depends(identity)):
        with store.connection(path) as db:
            records={str(k):store.find(db,user,"records",str(k)) for k in data.records}
            photos=[]
            for uid in data.photos:
                row=db.execute("SELECT * FROM attachments WHERE owner=? AND id=? AND mime='image/jpeg'",
                               (user,str(uid))).fetchone()
                if not row or row["record_id"] not in records:
                    raise HTTPException(404,"找不到所選紀錄的照片")
                photos.append(dict(bytes=row["content"],mime_type=row["mime"],caption=records[row["record_id"]]["title"]))
        from datetime import datetime
        return report(data,sorted(records.values(),key=lambda r:datetime.fromisoformat(r["occurred_at"])),photos)

    @router.get("/backup")
    def backup(user=Depends(identity)):
        out=io.BytesIO()
        with store.connection(path) as db,ZipFile(out,"w",ZIP_DEFLATED) as z:
            db.execute("BEGIN")
            docs={k:store.listing(db,user,k) for k in ("profile","projects","records","draft","calendar","goals","enrollments","ai_jobs","books")}
            docs["revisions"]=[dict(r) for r in db.execute("SELECT record_id,doc,changed FROM revisions WHERE owner=?",(user,))]
            for row in db.execute("SELECT * FROM attachments WHERE owner=?",(user,)):
                z.writestr(f"files/{row['record_id']}/{row['id']}.{EXT[row['mime']]}",row["content"])
            z.writestr("trace.json",json.dumps(docs,ensure_ascii=False,indent=2))
        raw=out.getvalue()
        with store.connection(path) as db:
            db.execute("INSERT OR IGNORE INTO backups VALUES(?,?)",(user,hashlib.sha256(raw).hexdigest()))
        return download(raw,"application/zip","trace.zip")

    @router.delete("/account",status_code=204)
    def erase(confirm:str,user=Depends(identity)):
        if confirm!="DELETE":
            raise HTTPException(422,"請先確認刪除")
        if backend!="local":
            raise HTTPException(409,"雲端刪除尚未開放")
        with store.connection(path) as db:
            db.execute("DELETE FROM users WHERE id=?",(user,))
        return Response(status_code=204)
