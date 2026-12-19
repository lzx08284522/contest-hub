"""Layout contracts, cross-page attribution and deduplication without network access."""
from discovery.admissions import parse
from discovery.admission_batch import merge_rows,nttu,skill,apply


class Page:
    def __init__(self,n,text,blocks=()):
        self.number=n
        self.text=text
        self.blocks=blocks

    def get_text(self,mode="text"):
        if mode=="blocks":
            return [(100,182,290,206,x) for x in self.blocks]
        return self.text


def test_continuation_needs_physical_and_printed_sequence():
    footer="116學年度四技二專特殊選才入學聯合招生簡章"
    first=Page(0,"同分參酌順序範例大學資訊工程系評分項目招生組別技職特才及實驗教育組備審資料審查100%志願代碼1234567招生名額3名資格條件：1.證明"+footer+"60"+footer,["資格條件：","1.證明"])
    text="指定項目甄審費繳費暨備審資料上傳截止時間116.01.15(五)21:00備審資料繳交說明學習成果指定項目甄審日期"
    row,=parse([first,Page(1,text+footer+"61")])
    assert row["review_page"]==2 and row["review_excerpt"]=="學習成果"
    assert row["page"]==1 and row["eligibility_excerpt"]=="資格條件：1.證明"
    for other in [text+footer+"62",text+"志願代碼"+footer+"61"]:
        row,=parse([first,Page(1,other)])
        assert row["upload_deadline"] is None and row["review_excerpt"] is None


def test_duplicates_and_partial_do_not_publish():
    item=dict(year=2027,channel="技優甄審",group="25電子",code="25-002",seats=2,school="範例大學")
    known={(2027,"技優甄審","25-002","25電子"):item}
    assert merge_rows([item.copy()],known)[0]["status"]=="partial"
    assert merge_rows([dict(item,seats=3)],known)[0]["status"]=="recheck"
    rows=merge_rows([item.copy(),item.copy(),dict(item,year=2028)],known)
    assert [r["status"] for r in rows]==["recheck","needs_review"]


def test_skill_and_quota_table():
    raw="同分參酌順序範例大學資工系評分項目招生類別25電子性別要求不要求學習歷程備審資料審查100%志願代碼25-001招生名額3--116學年度四技二專技優甄審入學招生簡章51"
    row,=skill([Page(0,raw)])
    assert row["seats"]==3 and row["eligibility"] is None and row["deadline"] is None
    assert not list(skill([Page(0,raw.replace("25-001","20-001"))]))
    heading="學校總表【以招生群（類）別分類】-一般組116學年度四技二專甄選入學招生簡章89"
    block="範例科技大學\n101013-資訊工程系\n04資電\n19\n1\n1\n1"
    row,=apply([Page(0,heading,[block])])
    assert row["seats"]==19 and row["printed"]==89
    assert not list(nttu("115申請入學".encode()))
