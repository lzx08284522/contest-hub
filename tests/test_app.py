"""app.py 整合測試：首頁篩選排序、詳細頁、手動新增表單驗證與 /api/upcoming JSON。"""

from datetime import date, timedelta

import crawler
import db


def _seed_contests():
    today = date.today()
    rows = [
        crawler.make_row(
            title="全國高職工業類技藝競賽",
            url="https://example.com/vocational-soon",
            deadline=(today + timedelta(days=5)).isoformat(),
            organizer="教育部",
            summary="高職工業類學生技藝競賽",
            source="測試",
        ),
        crawler.make_row(
            title="全國高中職機器人創意競賽",
            url="https://example.com/both-later",
            deadline=(today + timedelta(days=20)).isoformat(),
            organizer="主辦單位B",
            summary="高中職皆可組隊參加",
            source="測試",
        ),
        crawler.make_row(
            title="已截止高中科展公告",
            url="https://example.com/expired",
            deadline=(today - timedelta(days=3)).isoformat(),
            organizer="科教館",
            summary="高中科學展覽",
            source="測試",
        ),
        crawler.make_row(
            title="未公布截止日公告",
            url="https://example.com/no-deadline",
            deadline=None,
            organizer="某單位",
            summary="技能競賽消息",
            source="測試",
            published_at=today.isoformat(),
        ),
    ]
    for r in rows:
        db.upsert(r)


def test_index_filters_and_sorting(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "目前沒有符合條件的競賽資料" in res.get_data(as_text=True)

    _seed_contests()

    # 篩選「高職」應包含「高職」與「高中高職皆可」，排除純「高中」
    res_v = client.get("/?level=高職")
    html_v = res_v.get_data(as_text=True)
    assert res_v.status_code == 200
    assert "全國高職工業類技藝競賽" in html_v
    assert "全國高中職機器人創意競賽" in html_v
    assert "已截止高中科展公告" not in html_v

    # 只顯示尚未截止
    res_up = client.get("/?upcoming=1")
    html_up = res_up.get_data(as_text=True)
    assert "全國高職工業類技藝競賽" in html_up
    assert "全國高中職機器人創意競賽" in html_up
    assert "已截止高中科展公告" not in html_up
    assert "未公布截止日公告" not in html_up


def test_detail_page_and_404(client):
    _seed_contests()
    res = client.get("/contest/1")
    assert res.status_code == 200
    html = res.get_data(as_text=True)
    assert "全國高職工業類技藝競賽" in html
    assert "僅供參考，請以當年度簡章為準" in html
    assert "系統分類判斷依據" in html

    res_404 = client.get("/contest/99999")
    assert res_404.status_code == 404


def test_manual_add_validation_and_duplicate_check(client):
    assert client.get("/add").status_code == 200

    # 缺少標題與無效網址
    bad = client.post(
        "/add",
        data={"title": "", "url": "not-a-url", "deadline": "999/99/99"},
    )
    assert bad.status_code == 200
    bad_html = bad.get_data(as_text=True)
    assert "請輸入競賽標題" in bad_html
    assert "原始連結格式不正確" in bad_html
    assert "截止日期格式不正確" in bad_html

    # 成功新增（支援民國年日期）
    ok = client.post(
        "/add",
        data={
            "title": "第116梯次中學生小論文比賽",
            "url": "https://www.shs.edu.tw/custom-116",
            "organizer": "全國高級中等學校圖書館輔導團",
            "deadline": "116/03/15",
            "level": "auto",
            "category": "auto",
            "summary": "高中職小論文寫作比賽",
        },
        follow_redirects=True,
    )
    assert ok.status_code == 200
    ok_html = ok.get_data(as_text=True)
    assert "已成功新增競賽資料" in ok_html
    assert "2027-03-15" in ok_html

    # 重複連結檢查
    dup = client.post(
        "/add",
        data={
            "title": "重複的比賽",
            "url": "https://www.shs.edu.tw/custom-116",
        },
    )
    assert dup.status_code == 200
    assert "這個競賽連結已經存在於資料庫中" in dup.get_data(as_text=True)


def test_api_upcoming_returns_json(client):
    _seed_contests()
    res = client.get("/api/upcoming")
    assert res.status_code == 200
    assert res.is_json

    data = res.get_json()
    assert isinstance(data, dict)
    assert "items" in data
    assert isinstance(data["items"], list)
    assert data["count"] == 2
    assert "僅供參考，請以當年度簡章為準" in data["disclaimer"]

    titles = [item["title"] for item in data["items"]]
    assert titles == ["全國高職工業類技藝競賽", "全國高中職機器人創意競賽"]
    assert data["items"][0]["days_left"] == 5
