"""Owner-scoped, deterministic evidence summaries and calendar export."""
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
    goals=[]
    for goal in rows("goals"):
        dept=goal["department"]
        verified=(goal["university"] in ("國立虎尾科技大學","虎尾科技大學","虎科大") and
                  dept in ("資訊工程系","資工系") and goal.get("admission_year")==2027 and
                  goal.get("channel") in ("特殊選才","四技二專特殊選才","技職特才及實驗教育組"))
        topics=set()
        for keys,terms in [(("資訊","資工"),("程式","演算法","資料結構","資訊","APCS")),
                           (("電子","電機"),("電路","電子","嵌入式","機器人")),
                           (("設計",),("設計","繪圖","視覺"))]:
            if any(k in dept for k in keys):
                topics.update(terms)
        matches=[]
        for r in records:
            text=" ".join([r["title"],r.get("learning",""),*r.get("tags",[])])
            found=sorted(t for t in topics if t.casefold() in text.casefold())
            if found:
                matches.append(dict(id=r["id"],title=r["title"],terms=found,evidence=counts.get(r["id"],0)))
        goals.append(dict(id=goal["id"],official=NFU if verified else None,matches=matches,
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

