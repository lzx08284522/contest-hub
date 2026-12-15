"""Local recovery codes, session revocation and owner-bound backup restore."""
import io
import json
import secrets
from hashlib import sha256
from zipfile import ZipFile
from pathlib import PurePosixPath

from fastapi import Depends, HTTPException, Request, UploadFile
from pydantic import Field, SecretStr

from . import store
from .models import Input, Credentials
from .files import EXT


class Verify(Input):
    current: SecretStr = Field(min_length=10,max_length=128)


class Replace(Verify):
    password: SecretStr = Field(min_length=10,max_length=128)


class Reset(Credentials):
    recovery: SecretStr = Field(min_length=20,max_length=100)


class Privacy(Input):
    allow_cloud: bool=False
    allow_local: bool=False
    reminders: bool=False


def reset(db,user,password):
    salt=secrets.token_bytes(16)
    db.execute("UPDATE users SET salt=?,digest=? WHERE id=?",
               (salt,store.password_hash(password.get_secret_value(),salt),user))
    db.execute("DELETE FROM sessions WHERE owner=?",(user,))
    db.execute("DELETE FROM recovery WHERE owner=?",(user,))


def restore(db,user,raw):
    digest=sha256(raw).hexdigest()
    db.execute("BEGIN IMMEDIATE")
    if not db.execute("SELECT 1 FROM backups WHERE owner=? AND digest=?",(user,digest)).fetchone():
        raise HTTPException(422,"僅能復原此帳號在本機下載且內容未變更的新版 ZIP。")
    before=db.total_changes
    with ZipFile(io.BytesIO(raw)) as z:
        data=json.loads(z.read("trace.json"))
        for kind in ("profile","projects","records","draft","calendar","goals","enrollments","ai_jobs","books"):
            for item in data[kind]:
                key=item.pop("id")
                if not db.execute("SELECT 1 FROM entries WHERE owner=? AND kind=? AND id=?",(user,kind,key)).fetchone():
                    store.save(db,user,kind,key,item)
        for r in data["revisions"]:
            fields=(user,r["record_id"],r["doc"],r["changed"])
            if not db.execute("SELECT 1 FROM revisions WHERE owner=? AND record_id=? AND doc=? AND changed=?",fields).fetchone():
                db.execute("INSERT INTO revisions(owner,record_id,doc,changed) VALUES(?,?,?,?)",fields)
        types={ext:m for m,ext in EXT.items()}
        for name in z.namelist():
            if name.startswith("files/"):
                p=PurePosixPath(name)
                db.execute("INSERT OR IGNORE INTO attachments(owner,record_id,id,mime,content) VALUES(?,?,?,?,?)",
                           (user,p.parent.name,p.stem,types[p.suffix[1:]],z.read(name)))
    if db.execute("SELECT coalesce(sum(length(content)),0) FROM attachments WHERE owner=?",(user,)).fetchone()[0]>100*1024**2:
        raise HTTPException(413,"復原後超過附件容量，已取消全部變更")
    return {"restored":db.total_changes-before}


def routes(router,identity,path,backend):
    def verify(db,user,data):
        if backend!="local":
            raise HTTPException(409,"請透過身分提供者管理密碼")
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT salt,digest FROM users WHERE id=?",(user,)).fetchone()
        if not row or not secrets.compare_digest(store.password_hash(data.current.get_secret_value(),row[0]),row[1]):
            raise HTTPException(403,"目前密碼不正確")

    @router.post("/account/code")
    def code(data:Verify,user=Depends(identity)):
        with store.connection(path) as db:
            verify(db,user,data)
            secret=secrets.token_urlsafe(30)
            db.execute("INSERT OR REPLACE INTO recovery VALUES(?,?)",(user,store.fingerprint(secret)))
            return {"code":secret}

    @router.post("/account/password")
    def password(data:Replace,user=Depends(identity)):
        with store.connection(path) as db:
            verify(db,user,data)
            reset(db,user,data.password)
        return {"login_required":True}

    @router.post("/account/reset")
    def recover(data:Reset):
        with store.connection(path) as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT owner FROM recovery JOIN users ON id=owner WHERE email=? AND recovery.hash=?",
                (data.email.lower(),store.fingerprint(data.recovery.get_secret_value()))).fetchone()
            if backend!="local" or not row:
                raise HTTPException(403,"信箱或復原碼無效")
            reset(db,row[0],data.password)
        return {"login_required":True}

    @router.post("/account/revoke")
    def revoke(request:Request,user=Depends(identity)):
        if backend!="local":
            raise HTTPException(409,"請透過身分提供者管理工作階段")
        with store.connection(path) as db:
            keep=store.fingerprint(request.headers["authorization"].split()[-1])
            count=db.execute("DELETE FROM sessions WHERE owner=? AND hash<>?",(user,keep)).rowcount
            return {"revoked":count}

    @router.get("/privacy")
    def privacy(user=Depends(identity)):
        with store.connection(path) as db:
            data=store.listing(db,user,"privacy")
            return {k:data[0].get(k,False) for k in Privacy.model_fields} if data else Privacy().model_dump()

    @router.put("/privacy")
    def update(data:Privacy,user=Depends(identity)):
        with store.connection(path) as db:
            store.save(db,user,"privacy",user,data.model_dump())
            return data

    @router.post("/account/restore")
    def restore_backup(file:UploadFile,user=Depends(identity)):
        raw=file.file.read(115*1024**2+1)
        if len(raw)>115*1024**2:
            raise HTTPException(413,"備份過大")
        with store.connection(path) as db:
            return restore(db,user,raw)

