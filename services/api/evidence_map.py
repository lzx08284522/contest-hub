"""Explicit record fields are facts supplied by the owner. Gaps are questions, never inferred facts."""
from . import store

FIELDS={
    "motivation":("學習動機","什麼具體事件讓你開始這項學習？"),
    "objective":("學習目標","當時如何定義完成？你用什麼方式檢查？"),
    "background":("背景知識","開始之前已經知道什麼？最不熟悉哪個概念？"),
    "principle":("技術原理","哪個方法或原理影響你的選擇？你如何驗證？"),
    "raw_text":("實作過程","實際操作的第一步與最後一步是什麼？"),
    "problem":("遇到的問題","哪一次結果和預期不同？有何具體現象？"),
    "cause":("問題分析","當時懷疑哪些原因？哪個觀察讓你排除其他可能？"),
    "solution":("解決方法","做了哪個改動？如何判斷改動有效？"),
    "contribution":("個人貢獻","你親自處理哪個部分？有哪些作品或紀錄能對應？"),
    "teamwork":("團隊合作","如果有合作，哪些工作由同伴完成？如何分工？"),
    "outcome":("實際成果","最後觀察到什麼結果？有什麼可以核對的證據？"),
    "reflection":("心得反思","經驗如何改變你原先的想法？"),
    "growth":("能力成長","現在可以獨立完成哪一步？和開始時有何差別？"),
    "future":("未來改進","下一次會改變哪一步？怎樣知道有改善？")
}


def inspect(db,owner,ids):
    records=[]
    for uid in ids:
        row=store.find(db,owner,"records",str(uid))
        fields=[]
        for k,(label,prompt) in FIELDS.items():
            value=(row.get(k) or "").strip()
            fields.append(dict(label=label,excerpt=value[:250] or None,
                               question=None if value else f"「{row['title']}」{prompt}"))
        records.append(dict(title=row["title"],fields=fields,tags=row.get("tags",[])))
    return records
