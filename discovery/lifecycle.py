"""Track explicit edition years separately from deadline years."""
import re
from datetime import date, datetime, timedelta, timezone


def lifecycle(row, today=None):
    today = today or datetime.now(timezone(timedelta(hours=8))).date()
    years = set()
    for year, kind in re.findall(r"(?<!\d)(20\d\d|1\d\d)(學年度|年度|年)(?!\s*\d+月)",
                                 row.get("title") or ""):
        years.add((int(year) + (1911 if len(year) == 3 else 0), kind))
    year, kind = years.pop() if len(years) == 1 else (None, None)
    try:
        start, end = [date.fromisoformat(row[k]) if row.get(k) else None
                      for k in ("registration_start", "deadline")]
    except (ValueError, TypeError):
        start = end = None
    status = "未知"
    if start and end and start > end:
        status = "日期衝突"
    elif end and today > end:
        status = "已截止"
    elif start and start > today:
        status = "尚未開始"
    elif start and end:
        status = "報名中"
    elif end:
        status = "截止日已知，開放日未知"
    return dict(year=year, year_kind=kind, registration_status=status)
