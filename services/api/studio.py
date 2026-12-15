"""One narrative model for editable drafts, print previews, PDF and DOCX."""
import base64
import io
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import Field
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image
from portfolio import render_html_to_pdf
from . import store
from .files import download, DOCX
from .models import Input, Text, Title

THEMES = {
    "課程學習成果": ("155862", ["課程問題與動機","學習目標","練習與探索","問題與修正","作品與收穫","課後反思"]),
    "自主學習成果": ("31517F", ["我的起點","學習計畫","執行紀錄","調整策略","自主學習成果","下一步"]),
    "專題製作成果": ("553787", ["問題背景","設計目標","原型與分工","測試與改良","專題成果","限制與展望"]),
    "競賽及社團經歷": ("9A4326", ["參與契機","團隊目標","準備與個人角色","困難與應變","實際表現","事後檢討"]),
    "志工服務及多元表現": ("426636", ["服務緣起","需求與目標","參與過程","回應挑戰","觀察與影響","自我反思"]),
}


class Chapter(Input):
    heading: str = Field(max_length=160)
    body: Text = ""


class Asset(Input):
    id: UUID
    caption: str = Field(default="",max_length=250)


class Book(Input):
    title: str = Field(max_length=160)
    cover: str = Field(default="",max_length=800)
    template: Title
    font: Literal["Microsoft JhengHei","PMingLiU","DFKai-SB"]="Microsoft JhengHei"
    size: int = Field(default=12,ge=10,le=18)
    margin: int = Field(default=18,ge=10,le=30)
    width: int = Field(default=85,ge=30,le=100)
    columns: Literal[1,2]=1
    toc: bool=True
    pages: bool=True
    chapters: list[Chapter]=Field(max_length=20)
    records: list[UUID]=Field(default_factory=list,max_length=50)
    assets: list[Asset]=Field(default_factory=list,max_length=20)
    revision: int=Field(default=0,ge=0)


def material(db,user,book):
    if book.template not in THEMES:
        raise HTTPException(422,"無此模板")
    for key in book.records:
        store.find(db,user,"records",str(key))
    items=[]
    for asset in book.assets:
        row=db.execute("SELECT record_id,mime,content FROM attachments WHERE owner=? AND id=?",
                       (user,str(asset.id))).fetchone()
        if not row or UUID(row[0]) not in book.records:
            raise HTTPException(404,"附件已移除或未包含所屬紀錄")
        items.append((row[2] if row[1]=="image/jpeg" else None,asset.caption or row[1]))
    return items


def pdf(book,items):
    color=THEMES[book.template][0]
    counter='content:"第 " counter(page) " / " counter(pages) " 頁";' if book.pages else ""
    html=f"""<!doctype html><meta charset="utf-8"><style>
    @page{{size:A4;margin:{book.margin}mm;@bottom-right{{{counter}font-size:10pt}}}}
    body{{font:{book.size}pt/1.7 '{book.font}',sans-serif;color:#203342;overflow-wrap:anywhere}}
    h1,h2,h3{{color:#{color};break-after:avoid;line-height:1.4}}
    header{{border-top:10px solid #{color};padding:12mm 4mm 5mm;background:#{color}0c}}
    h1{{font-size:2em}}p{{white-space:pre-wrap;orphans:3;widows:3}}
    main{{break-before:page}}h2{{border-bottom:1px solid #{color};padding-bottom:4mm}}
    figure{{break-inside:avoid;margin:4mm 0;text-align:center}}
    .gallery{{display:grid;grid-template-columns:repeat({book.columns},minmax(0,1fr));gap:4mm}}
    img{{width:{book.width}%;max-height:130mm;object-fit:contain}}
    figcaption{{font-size:10pt}}a{{color:inherit;text-decoration:none}}
    </style><header>{escape(book.template)}<h1>{escape(book.title)}</h1><p>{escape(book.cover)}</p></header>"""
    if book.toc:
        html+="<h2>目錄</h2>"+"".join(f'<div><a href="#c{i}">{i}　{escape(c.heading)}</a></div>' for i,c in enumerate(book.chapters,1))
        if items:
            html+="<div>附錄　照片與佐證</div>"
    html+="<main>"
    for i,c in enumerate(book.chapters,1):
        html+=f'<h2 id="c{i}">{i}　{escape(c.heading)}</h2><p>{escape(c.body)}</p>'
    if items:
        html+='<h2>附錄　照片與佐證</h2><div class="gallery">'
        for image,caption in items:
            img='<img src="data:image/jpeg;base64,'+base64.b64encode(image).decode()+'">' if image else ""
            html+=f"<figure>{img}<figcaption>{escape(caption)}</figcaption></figure>"
        html+="</div>"
    with TemporaryDirectory() as d:
        path=Path(d)/"book.pdf"
        info=render_html_to_pdf(html+"</main>",path,title=book.title)
        if info["renderer"]!="playwright_chromium":
            raise HTTPException(503,"列印引擎未就緒")
        return path.read_bytes()


def word(book,items):
    doc=Document()
    sec=doc.sections[0]
    sec.page_width,sec.page_height=Mm(210),Mm(297)
    sec.left_margin=sec.right_margin=sec.top_margin=sec.bottom_margin=Mm(book.margin)
    sec.footer_distance=Mm(5)
    for key in ["Normal","Title","Heading 1","Heading 2"]:
        style=doc.styles[key]
        style.font.name=book.font
        style.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"),book.font)
        style.font.size=Pt(book.size+{"Title":12,"Heading 1":5,"Heading 2":2}.get(key,0))
        if key!="Normal":
            style.font.color.rgb=RGBColor.from_string(THEMES[book.template][0])
    if book.pages:
        field=OxmlElement("w:fldSimple")
        field.set(qn("w:instr"),"PAGE")
        sec.footer.paragraphs[0]._p.append(field)
    doc.add_paragraph(book.template)
    doc.add_heading(book.title,0)
    doc.add_paragraph(book.cover)
    if book.toc:
        doc.add_heading("目錄",1)
        for i,c in enumerate(book.chapters,1):
            doc.add_paragraph(f"{i}　{c.heading}")
        if items:
            doc.add_paragraph("附錄　照片與佐證")
    doc.add_page_break()
    for i,c in enumerate(book.chapters,1):
        doc.add_heading(f"{i}　{c.heading}",1)
        doc.add_paragraph(c.body)
    if items:
        doc.add_heading("附錄　照片與佐證",1)
        table=doc.add_table(rows=0,cols=book.columns)
        for index,(image,caption) in enumerate(items):
            if index%book.columns==0:
                row=table.add_row()
                row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            cell=row.cells[index%book.columns]
            if image:
                with Image.open(io.BytesIO(image)) as im:
                    width=min((210-2*book.margin-10)*book.width/100/book.columns,130*im.width/im.height)
                cell.paragraphs[0].add_run().add_picture(io.BytesIO(image),width=Mm(width))
            cell.add_paragraph(caption)
    out=io.BytesIO()
    doc.save(out)
    return out.getvalue()


def routes(api,router,identity,path):
    api.mount("/studio",StaticFiles(directory=Path(__file__).parent/"web",html=True),name="studio")

    @router.get("/studio")
    def read(user=Depends(identity)):
        with store.connection(path) as db:
            draft=store.listing(db,user,"books")
            files=[dict(r) for r in db.execute("SELECT id,record_id,mime,length(content) size FROM attachments WHERE owner=?",(user,))]
        return {"templates":{k:v[1] for k,v in THEMES.items()},"draft":draft[0] if draft else None,"files":files}

    @router.put("/studio")
    def save(book:Book,user=Depends(identity)):
        with store.connection(path) as db:
            db.execute("BEGIN IMMEDIATE")
            previous=store.listing(db,user,"books")
            if book.revision!=(previous[0]["revision"] if previous else 0):
                raise HTTPException(409,"另一視窗已儲存，請先下載本頁草稿再重新整理")
            material(db,user,book)
            book.revision+=1
            store.save(db,user,"books",user,book.model_dump(mode="json"))
            return {"revision":book.revision}

    @router.post("/studio/{fmt}")
    def export(fmt:Literal["pdf","docx"],book:Book,user=Depends(identity)):
        if not book.title.strip() or not book.chapters or any(not c.heading.strip() for c in book.chapters):
            raise HTTPException(422,"請填寫標題及章節名稱")
        with store.connection(path) as db:
            items=material(db,user,book)
        if fmt=="docx":
            return download(word(book,items),DOCX,"trace.docx")
        return download(pdf(book,items),"application/pdf","trace.pdf")

