"""Produce and inspect five reports via the live API under a dedicated QA owner."""
import io
import secrets
from pathlib import Path
from zipfile import ZipFile

import docx
import httpx
import pymupdf
from PIL import Image

out = Path('.ai_cache/reports')
out.mkdir(parents=True, exist_ok=True)
client = httpx.Client(base_url='http://127.0.0.1:8000/api/v1/',timeout=90,trust_env=False)
def post(path, **kwargs):
    res = client.post(path, **kwargs)
    res.raise_for_status()
    return res

auth = post('auth/register', json={'email':secrets.token_hex(12)+'@example.invalid',
                                  'password':secrets.token_hex(18)}).json()
client.headers['Authorization']='Bearer '+auth['access_token']
titles = ['程式除錯筆記','資料視覺化實作','團隊討論反思','研究問題與方法','專題學習時間軸']
images=[]
records=[]
for index,title in enumerate(titles,1):
    project=post('projects',json=dict(title='驗收用例｜'+title)).json()
    payload=dict(title=title,project_id=project['id'],draft=False,
                 occurred_at=f'2026-12-0{index}T10:00:00+08:00', tags=['測試資料'],
                 raw_text='合成測試素材，不代表學生真實經歷。',learning='記錄步驟與結果。',
                 problem='如何檢查報告是否遺漏段落？',solution='比對各頁標題與內文。',
                 outcome='下方為測試介面截圖。',reflection='逐項核對繁體中文與圖片。')
    if index==5:
        payload['reflection']='\n'.join(f'第{n:03d}筆｜測試長文分頁與圖文位置，確認每一段的文字、標點及行距。' for n in range(1,81))
    rid=post('records',json=payload).json()['id']
    records.append(rid)
    path=f'records/{rid}/evidence'
    picture=Path('.ai_cache/auth-evidence/chromium-fresh-reload.png').read_bytes()
    photo=post(path,files={'file':('dashboard.png',picture,'image/png')}).json()['id']
    post(path,files={'file':('notes.txt',title.encode(),'text/plain')})
    selection=dict(title='驗收｜'+title,records=records if index==5 else [rid],
                   style=['academic','tech','creative'][index%3],photos=[photo])
    for ext in ('pdf','docx'):
        content=post('exports',json=dict(selection,format=ext)).content
        (out/f'{index}.{ext}').write_bytes(content)
    word=docx.Document(out/f'{index}.docx')
    assert len(word.inline_shapes)==1
    assert payload['reflection'] in '\n'.join(p.text for p in word.paragraphs)
    with pymupdf.open(out/f'{index}.pdf') as pdf:
        text=''
        for page in pdf:
            text+=page.get_text()
            pic=page.get_pixmap(matrix=pymupdf.Matrix(1.4,1.4))
            pic.save(out/f'{index}-p{page.number+1}.png')
            image=Image.frombytes('RGB',(pic.width,pic.height),pic.samples)
            image.thumbnail((200,285))
            images.append(image)
            assert page.get_text().strip()
            for x,y,r,b,*_ in page.get_text('words'):
                assert x>=0 and y>=0 and r<=page.rect.width+1 and b<=page.rect.height+1
        print(index,len(pdf),'pages',len(text),'characters')
        assert title in text.replace(' ','')
        assert '一、活動過程與實作' in pdf[0].get_text().replace(' ','')
        assert '二、活動照片紀錄' in text.replace(' ','')
        assert '10:00' in text
        assert any(p.get_images() for p in pdf)
        if index==5:
            assert len(pdf)>1
            assert all(f'第{n:03d}筆' in ''.join(text.split()) for n in range(1,81))
sheet=Image.new('RGB',(4*204,((len(images)+3)//4)*290),'#aaa')
for i,image in enumerate(images):
    sheet.paste(image,(204*(i%4),290*(i//4)))
sheet.save(out/'overview.png')
with ZipFile(io.BytesIO(client.get('backup').content)) as z:
    assert all(r in z.read('trace.json').decode() for r in records)
    assert len(z.namelist())==11
print('PASS reports + backup')

