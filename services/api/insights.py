"""Owner-scoped, deterministic evidence summaries and calendar export."""
import json
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from itertools import combinations

from fastapi import Depends
from icalendar import Alarm, Calendar, Event

from export import TAIPEI_TZ
from . import store
from .files import download

NFU = {
    "title": "116 學年度虎尾科大資訊工程系・四技二專特殊選才（技職特才及實驗教育組，1071011）",
    "source": "https://www.jctv.ntut.edu.tw/downloads/116/s42/116_s42_general_regulations2.pdf#page=97",
    "verified": "2026-12-15",
    "rule": "高中階段須具備下列一項並附證明。CPE 答對至少 3 題、APCS 識讀和實作合計至少 4 級分，或國內外資訊應用競賽前三名。仍須依簡章確認組別、共通資格及備審文件。",
}


ADMISSIONS = [
    dict(NFU, school="國立虎尾科技大學",department="資訊工程系",year=2027,channel="四技二專特殊選才",
         review="備審 100%，含成績排名、學習報告、自傳與讀書計畫等。"),
    dict(school="國立虎尾科技大學",department="光電工程系",year=2027,channel="四技二專特殊選才",
         title="116 學年度虎尾科大光電工程系・技職特才及實驗教育組 1071010",
         rule="可依工程類教育部或全國大型競賽獲獎或進複賽、數理優秀且修畢至少四門光電課程，或數理資訊特殊表現等路徑擇一附證。",
         review="成績排名 20%、競賽或特殊表現 50%、自傳 20%、其他資料 10%。",
         source=NFU["source"].split("#")[0]+"#page=96",verified="2026-12-15"),
    dict(school="國立虎尾科技大學",department="電子工程系",year=2027,channel="四技二專特殊選才",
         title="116 學年度虎尾科大電子工程系・技職特才及實驗教育組 1071012",
         rule="電子相關發明獲專利或國內外發明展獲獎，或 CPE 答對至少五題。擇一附證。",
         review="備審 100%，請核對資格證明、特殊表現、成績、自傳及讀書計畫。",
         source=NFU["source"].split("#")[0]+"#page=99",verified="2026-12-15"),
    dict(school="淡江大學",department="資訊工程學系",year=2027,channel="特殊選才",
         title="116 學年度淡江大學資訊工程學系特殊選才",
         rule="可用 APCS 兩科合計至少四級分、指定競賽獎項、開源或公開作品、附 GitHub 的程式作品或其他符合簡章的潛力證明等途徑擇一。",
         review="書審與面試各 50%。審查包含成績、特殊表現、自傳與讀書計畫等。",
         source="https://adms.az.tku.edu.tw/File/Userfiles/0000000093/files/116特殊選才招生簡章(FINAL).pdf#page=20",
         seats=6,page=20,printed=16,scoring="書審及面試各 50%",important="面試 2026-12-06 09:00",
         verified="2026-12-15"),
]


for detail in json.loads(Path(__file__).with_name("s42.json").read_text("utf8")):
    existing=next((r for r in ADMISSIONS if detail["code"] in r["title"]),None)
    if existing:
        existing.update(detail)
    else:
        ADMISSIONS.append(detail)


PARTIAL=json.loads(Path(__file__).with_name("admission_fields.json").read_text("utf8"))


def match_rule(goal):
    school={"虎尾科技大學":"國立虎尾科技大學","虎科大":"國立虎尾科技大學"}.get(goal["university"],goal["university"])
    dept=goal["department"].replace("學系","系").replace("資工系","資訊工程系")
    for rule in ADMISSIONS+PARTIAL:
        channels={rule["channel"]}
        if rule["channel"]=="技優甄審":
            channels.add("四技二專技優甄審")
        if rule["channel"]=="大學申請入學":
            channels.add("申請入學")
        if rule["channel"]=="四技二專特殊選才":
            channels.update({"特殊選才","技職特才及實驗教育組"})
        if (rule["school"]==school and rule["department"].replace("學系","系")==dept and
                goal.get("admission_year")==rule["year"] and goal.get("channel") in channels):
            return rule
    return None


def analyze(db, owner):
    def rows(kind):
        return store.listing(db,owner,kind)

    counts = dict(db.execute("SELECT record_id,count(*) FROM attachments WHERE owner=? GROUP BY record_id",(owner,)))
    records = [r for r in rows("records") if not r.get("draft",True)]
    monthly = defaultdict(Counter)
    projects = defaultdict(set)
    gaps = []
    for r in records:
        month = datetime.fromisoformat(r["occurred_at"]).astimezone(TAIPEI_TZ).strftime("%Y-%m")
        tags = set(r.get("tags",[]))
        monthly[month].update(tags)
        if r.get("project_id"):
            projects[r["project_id"]].update(tags)
        missing = [label for key,label in (("solution","解法"),("outcome","成果"),("reflection","反思"),("tags","能力標籤")) if not r.get(key)]
        if not counts.get(r["id"]):
            missing.append("佐證附件")
        if missing:
            gaps.append({"id":r["id"],"title":r["title"],"missing":missing})
    links = [{"a":a,"b":b,"tags":sorted(projects[a]&projects[b])}
             for a,b in combinations(sorted(projects),2) if projects[a]&projects[b]]
    from .models import catalog
    catalog_by_id={r["id"]:r for r in catalog()}
    profile=(rows("profile") or [{}])[0]
    enrolled={r["opportunity_id"]:r["status"] for r in rows("enrollments")}
    projects_by_id={p["id"]:p["title"] for p in rows("projects")}
    goals=[]
    for goal in rows("goals"):
        dept=goal["department"]
        verified=match_rule(goal)
        topics=set()
        for keys,terms in [(("資訊","資工"),("程式","演算法","資料結構","資訊","APCS")),
                           (("光電",),("光學","電子","光電","電路")),(("電子","電機"),("電路","電子","嵌入式","機器人")),
                           (("設計",),("設計","繪圖","視覺"))]:
            if any(k in dept for k in keys):
                topics.update(terms)
        matches=[]
        for r in records:
            activity=catalog_by_id.get(r.get("opportunity_id"),{})
            text=" ".join([r["title"],r.get("learning",""),r.get("outcome",""),r.get("contribution",""),
                           projects_by_id.get(r.get("project_id"),""),activity.get("title",""),*r.get("tags",[])])
            found=sorted(t for t in topics if t.casefold() in text.casefold())
            if found:
                matches.append(dict(id=r["id"],title=r["title"],terms=found,evidence=counts.get(r["id"],0)))
        keywords=topics|set(profile.get("interests",[]))
        today=datetime.now(TAIPEI_TZ).date().isoformat()
        options=[]
        for r in catalog_by_id.values():
            date=r.get("deadline")
            if not date or date<today or enrolled.get(r["id"]) in ("done","registered"):
                continue
            text=(r["title"]+" "+(r.get("summary") or "")).casefold()
            hit=sorted(t for t in keywords if t.casefold() in text)
            if hit:
                options.append(dict(title=r["title"],url=r["url"],reason="、".join(hit),deadline=date))
        options.sort(key=lambda r:r["deadline"])
        insufficient=[m["title"] for m in matches if not m["evidence"]]
        plan=[]
        if not matches:
            plan.append("尚無主題詞命中的已整理紀錄。先選一個相關問題，記錄實作步驟和結果。")
        if insufficient:
            plan.append("以下紀錄沒有附件，可補過程截圖或作品說明："+"、".join(insufficient[:3]))
        if matches and not insufficient:
            plan.append("相關紀錄已有附件。下一步逐份比對原文、自己的分工與可查核的證據。")
        if verified:
            for word in ("APCS","CPE","專利","競賽","實作","科展"):
                if word not in verified["rule"]:
                    continue
                candidates=[r for r in records if word.casefold() in " ".join(
                    [r.get(k,"") for k in ("title","learning","outcome","contribution")]+r.get("tags",[])).casefold()]
                backed=[r["title"] for r in candidates if counts.get(r["id"])]
                plan.append("規則比對 · 簡章提及 "+word+"（可能是選項）"+(
                    "。可先核對附件與個人分工："+ "、".join(backed[:3]) if backed else
                    "。有相關紀錄，缺附件，請補佐證。" if candidates else "。尚無相符紀錄，若採此途徑請整理證明。"))
            plan.append("備審前依下列簡章逐項檢核；附件數量不代表符合資格。")
        goals.append(dict(id=goal["id"],official=verified,matches=matches,plan=plan,
                          recommendations=options[:3],
                          topics=sorted(topics)))
    return dict(months=dict(sorted(monthly.items())),links=links,gaps=gaps,goals=goals)


def ics(events):
    calendar=Calendar()
    calendar.add("prodid","-//Trace//Personal calendar//ZH-TW")
    calendar.add("version","2.0")
    for row in events:
        e=Event()
        e.add("uid",row["id"]+"@trace.local")
        e.add("dtstamp",datetime.now(timezone.utc))
        e.add("summary",row["title"])
        start=datetime.fromisoformat(row["starts_at"]).astimezone(TAIPEI_TZ)
        if row["kind"]=="deadline":
            e.add("dtstart",start.date())
            if row["status"]!="done":
                alarm=Alarm()
                alarm.add("action","DISPLAY")
                alarm.add("description",row["title"])
                alarm.add("trigger",-timedelta(days=1))
                e.add_component(alarm)
        else:
            e.add("dtstart",start.astimezone(timezone.utc))
        calendar.add_component(e)
    return calendar.to_ical()


def routes(router,identity,path):
    @router.get("/admission-fields")
    def verified_fields():
        return PARTIAL

    @router.get("/admissions")
    def admissions():
        return ADMISSIONS

    @router.get("/insights")
    def insights(user=Depends(identity)):
        with store.connection(path) as db:
            db.execute("BEGIN")
            return analyze(db,user)

    @router.get("/tags")
    def tags(user=Depends(identity)):
        with store.connection(path) as db:
            totals=Counter(tag for r in store.listing(db,user,"records")
                            if not r.get("draft",True) for tag in set(r.get("tags",[])))
        return [{"tag":key,"records":totals[key]} for key in sorted(totals)]

    @router.get("/notifications")
    def reminders(user=Depends(identity)):
        from .models import catalog
        today=datetime.now(TAIPEI_TZ).date()
        with store.connection(path) as db:
            watched={r["opportunity_id"]:r["status"] for r in store.listing(db,user,"enrollments")}
            events=store.listing(db,user,"calendar")
        pending={r["id"]:dict(title=r["title"],date=r["deadline"],opportunity_id=r["id"])
                 for r in catalog() if watched.get(r["id"]) in ("saved","preparing") and r.get("deadline")}
        for event in events:
            if event["kind"]!="deadline" or event["status"]=="done":
                continue
            oid=event.get("opportunity_id")
            if watched.get(oid) in ("registered","done"):
                continue
            due=datetime.fromisoformat(event["starts_at"]).astimezone(TAIPEI_TZ)
            pending.setdefault(oid or event["id"],dict(title=event["title"],date=due.date().isoformat(),event_id=event["id"]))
        return sorted((entry for entry in pending.values()
                       if today.isoformat()<=entry["date"]<=(today+timedelta(days=7)).isoformat()),
                      key=lambda entry:entry["date"])

    @router.get("/personal.ics")
    def personal(user=Depends(identity)):
        with store.connection(path) as db:
            return download(ics(store.listing(db,user,"calendar")),"text/calendar","trace.ics")

