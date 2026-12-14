"""全國高中職升學競賽整合網站（Flask 主程式）。"""

import os
import secrets
from collections import deque
from threading import Lock
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, abort, jsonify, redirect, render_template, request, send_file, url_for, session

import db
from crawler import parse_date
from rules import (
    DISCLAIMER,
    admission_notes,
    classify_category,
    classify_with_reason,
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
app.config["PUBLIC_MODE"] = os.getenv("CONTEST_PUBLIC") == "1"
app.secret_key = secrets.token_bytes(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=app.config["PUBLIC_MODE"])
_requests = deque()
_request_lock = Lock()
db.init()


@app.before_request
def public_access():
    if request.method == "POST" and request.headers.get("Sec-Fetch-Site") == "cross-site":
        abort(403)
    if app.config["PUBLIC_MODE"] and request.endpoint in {"add_contest", "admin_refresh", "search_center", "search_metrics"}:
        abort(403)


@app.after_request
def private_responses(response):
    if request.path.startswith(("/portfolio", "/api/admin", "/admin")):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def seed_empty_database():
    from export import restore_from_json
    with db.conn() as conn:
        if conn.execute("SELECT 1 FROM contests LIMIT 1").fetchone():
            return
    restore_from_json()


CATEGORIES = ["技藝/技能", "科學展覽", "程式/資訊", "專題/創意", "一般競賽"]
LEVELS = ["國中", "高中", "高職", "高中高職皆可", "未分類"]

CATEGORY_BADGE = {
    "技藝/技能": "text-bg-primary",
    "科學展覽": "text-bg-info",
    "程式/資訊": "text-bg-dark",
    "專題/創意": "text-bg-success",
    "一般競賽": "text-bg-secondary",
}

LEVEL_BADGE = {
    "高職": "bg-warning-subtle text-warning-emphasis border border-warning-subtle",
    "高中": "bg-primary-subtle text-primary-emphasis border border-primary-subtle",
    "高中高職皆可": "bg-success-subtle text-success-emphasis border border-success-subtle",
    "未分類": "bg-light text-secondary border",
}


def enrich_row(row, today: date | None = None) -> dict:
    """將資料庫 Row 轉成字典，並計算截止日倒數天數與標籤樣式。"""
    item = dict(row)
    today = today or datetime.now(timezone(timedelta(hours=8))).date()

    days_left = None
    deadline_text = "截止日未公布"
    deadline_badge = "bg-light text-secondary border"

    if item.get("deadline"):
        try:
            dl = date.fromisoformat(item["deadline"])
            days_left = (dl - today).days
            if days_left > 7:
                deadline_text = f"剩餘 {days_left} 天"
                deadline_badge = "text-bg-success"
            elif days_left > 0:
                deadline_text = f"倒數 {days_left} 天"
                deadline_badge = "text-bg-warning"
            elif days_left == 0:
                deadline_text = "今天截止"
                deadline_badge = "text-bg-danger"
            else:
                deadline_text = f"已截止 {abs(days_left)} 天"
                deadline_badge = "text-bg-secondary"
        except ValueError:
            pass

    item["days_left"] = days_left
    item["deadline_text"] = deadline_text
    item["deadline_badge"] = deadline_badge
    item["category"] = item.get("category") or "一般競賽"
    item["category_badge"] = CATEGORY_BADGE.get(item["category"], "text-bg-secondary")
    item["level"] = item.get("level") or "未分類"
    item["level_badge"] = LEVEL_BADGE.get(item["level"], "bg-light text-secondary border")
    return item


@app.route("/")
def index():
    """首頁：支援學制／類別篩選、關鍵字搜尋、只顯示尚未截止開關與依截止日排序。"""
    db.init()
    level = request.args.get("level", "").strip()
    category = request.args.get("category", "").strip()
    q = request.args.get("q", "").strip()
    upcoming_only = request.args.get("upcoming", "") in ("1", "on", "true")
    sort = request.args.get("sort", "deadline_asc")
    today_str = datetime.now(timezone(timedelta(hours=8))).date().isoformat()

    sql = "SELECT * FROM contests WHERE 1=1"
    args: list = []

    if level:
        # 選高中或高職時，也一併顯示「高中高職皆可」的競賽
        sql += """ AND (level = ? OR levels LIKE ?
                      OR (level = '高中高職皆可' AND ? IN ('高中','高職')))"""
        args.extend([level, f'%"{level}"%', level])

    if category:
        sql += " AND category = ?"
        args.append(category)

    if q:
        sql += " AND (title LIKE ? OR summary LIKE ? OR organizer LIKE ?)"
        args.extend([f"%{q}%"] * 3)

    if upcoming_only:
        sql += " AND deadline IS NOT NULL AND deadline >= ?"
        args.append(today_str)

    if sort == "deadline_desc":
        sql += " ORDER BY deadline IS NULL, deadline DESC, id DESC"
    elif sort == "newest":
        sql += " ORDER BY COALESCE(published_at, substr(created_at, 1, 10)) DESC, id DESC"
    else:
        sort = "deadline_asc"
        sql += " ORDER BY deadline IS NULL, deadline ASC, published_at DESC, id DESC"

    with db.conn() as c:
        raw_rows = c.execute(sql, args).fetchall()

    today = datetime.now(timezone(timedelta(hours=8))).date()
    rows = [enrich_row(r, today) for r in raw_rows]

    return render_template(
        "index.html",
        rows=rows,
        level=level,
        category=category,
        q=q,
        upcoming_only=upcoming_only,
        sort=sort,
        categories=CATEGORIES,
        disclaimer=DISCLAIMER,
    )


@app.route("/contest/<int:contest_id>")
def detail(contest_id: int):
    """競賽詳細頁：顯示完整摘要、升學關聯、分類判斷依據與原始連結。"""
    db.init()
    row = db.get_by_id(contest_id)
    if row is None:
        abort(404)
    item = enrich_row(row)
    added = request.args.get("added") == "1"
    return render_template(
        "detail.html",
        item=item,
        added=added,
        disclaimer=DISCLAIMER,
    )


def _is_valid_http_url(url: str) -> bool:
    """驗證網址必須為包含網域的 http:// 或 https://。"""
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


@app.route("/add", methods=["GET", "POST"])
def add_contest():
    """手動新增競賽後台：補入爬蟲抓不到或禁止爬取的競賽資訊，含欄位驗證與重複連結檢查。"""
    db.init()
    errors: list[str] = []
    form_data = {
        "title": "",
        "url": "",
        "organizer": "",
        "deadline": "",
        "published_at": "",
        "level": "auto",
        "category": "auto",
        "summary": "",
    }

    if request.method == "POST":
        for key in form_data:
            form_data[key] = request.form.get(key, "").strip()

        if not form_data["title"]:
            errors.append("請輸入競賽標題。")

        if not form_data["url"]:
            errors.append("請輸入官方原始連結。")
        elif not _is_valid_http_url(form_data["url"]):
            errors.append("原始連結格式不正確，請以 http:// 或 https:// 開頭。")
        elif db.exists_url(form_data["url"]):
            errors.append("這個競賽連結已經存在於資料庫中，請勿重複新增。")

        deadline_iso = None
        if form_data["deadline"]:
            deadline_iso = parse_date(form_data["deadline"])
            if not deadline_iso:
                errors.append("截止日期格式不正確，請輸入西元（如 2027-03-15）或民國年（如 116/03/15）。")

        published_iso = None
        if form_data["published_at"]:
            published_iso = parse_date(form_data["published_at"])
            if not published_iso:
                errors.append("公告日期格式不正確，請輸入西元（如 2026-12-08）或民國年（如 115/12/08）。")

        if not errors:
            combined_text = f"{form_data['title']} {form_data['summary']} {form_data['organizer']}"
            auto_level, auto_reason = classify_with_reason(combined_text)

            if form_data["level"] in LEVELS:
                final_level = form_data["level"]
                level_reason = f"由使用者手動指定為「{final_level}」（規則參考：{auto_reason}）"
            else:
                final_level = auto_level
                level_reason = auto_reason

            if form_data["category"] in CATEGORIES:
                final_category = form_data["category"]
            else:
                final_category = classify_category(combined_text)

            db.upsert(
                {
                    "title": form_data["title"],
                    "organizer": form_data["organizer"] or None,
                    "url": form_data["url"],
                    "deadline": deadline_iso,
                    "published_at": published_iso,
                    "level": final_level,
                    "level_reason": level_reason,
                    "category": final_category,
                    "admission": admission_notes(combined_text),
                    "summary": form_data["summary"][:300],
                    "source": "手動新增",
                }
            )
            with db.conn() as c:
                row = c.execute(
                    "SELECT id FROM contests WHERE url = ?", (form_data["url"],)
                ).fetchone()
            return redirect(url_for("detail", contest_id=row["id"], added=1))

    return render_template(
        "add.html",
        errors=errors,
        form_data=form_data,
        levels=LEVELS,
        categories=CATEGORIES,
    )


@app.route("/api/upcoming")
def upcoming():
    """提供即將截止競賽的 JSON API（預留給 ESP32、Google 日曆等後續階段串接）。"""
    db.init()
    today = datetime.now(timezone(timedelta(hours=8))).date()
    today_str = today.isoformat()
    level = request.args.get("level", "").strip()
    try:
        limit = min(max(int(request.args.get("limit", 5)), 1), 50)
    except ValueError:
        limit = 5

    sql = """
        SELECT id, title, organizer, url, deadline, published_at, level, category
        FROM contests
        WHERE deadline IS NOT NULL AND deadline >= ?
    """
    args: list = [today_str]
    if level:
        sql += """ AND (level = ? OR levels LIKE ?
                      OR (level = '高中高職皆可' AND ? IN ('高中','高職')))"""
        args.extend([level, f'%"{level}"%', level])
    sql += " ORDER BY deadline ASC, id ASC LIMIT ?"
    args.append(limit)

    with db.conn() as c:
        rows = c.execute(sql, args).fetchall()

    items = []
    for r in rows:
        item = dict(r)
        try:
            item["days_left"] = (date.fromisoformat(item["deadline"]) - today).days
        except ValueError:
            item["days_left"] = None
        items.append(item)

    return jsonify(
        {
            "count": len(items),
            "generated_at": today_str,
            "disclaimer": DISCLAIMER,
            "items": items,
        }
    )


PORTFOLIO_TMP_DIR = Path(__file__).with_name("tmp_portfolio")


def _cleanup_old_portfolio_jobs(max_age_seconds: int = 3600) -> None:
    """自動清理超過指定時間的學習歷程暫存檔，避免佔用空間或留存私人資料。"""
    if not PORTFOLIO_TMP_DIR.exists():
        return
    now = time.time()
    for p in PORTFOLIO_TMP_DIR.iterdir():
        try:
            if now - p.stat().st_mtime > max_age_seconds:
                if p.is_file():
                    p.unlink(missing_ok=True)
        except OSError:
            pass


@app.route("/portfolio", methods=["GET", "POST"])
def portfolio_page():
    """AI 學習歷程 PDF 產生器頁面（上傳照片 + 輸入心得 -> 一鍵生成 A4 PDF）。"""
    from portfolio import (
        THEMES,
        analyze_photos,
        generate_portfolio_content,
        optimize_image,
        optimize_pdf,
        render_html_to_pdf,
        render_portfolio_html,
    )

    _cleanup_old_portfolio_jobs()
    error = None
    result = None

    if request.method == "POST":
        reflection = request.form.get("reflection", "").strip()
        consent = request.form.get("ai_consent") == "on"
        if not reflection:
            error = "請輸入活動心得與經歷。"
        elif not consent:
            error = "請先勾選同意將照片與心得送交 AI 處理之告知事項。"
        else:
            style = request.form.get("style", "tech").strip()
            try:
                max_size_mb = float(request.form.get("max_size_mb", "4.0"))
            except ValueError:
                max_size_mb = 4.0

            if app.config["PUBLIC_MODE"]:
                now = time.monotonic()
                with _request_lock:
                    while _requests and now - _requests[0] > 60:
                        _requests.popleft()
                    if len(_requests) >= 6:
                        return render_template("portfolio.html", themes=THEMES, result=None,
                                               error="目前生成請求較多，請稍後再試。"), 429
                    _requests.append(now)
            uploaded = [f for f in request.files.getlist("photos") if f.filename]
            if len(uploaded) > 5 or len(reflection) > 6000:
                return render_template("portfolio.html", themes=THEMES, result=None,
                                       error="照片最多五張，心得限六千字。"), 400
            photos = []
            for f in uploaded:
                try:
                    opt_bytes, mime = optimize_image(f.read(6 * 1024 * 1024 + 1))
                except ValueError:
                    return render_template("portfolio.html", themes=THEMES, result=None,
                                           error="請使用 6 MB 以下、1600 萬像素以內的 JPEG、PNG 或 WebP 靜態照片。"), 400
                photos.append({"filename": f"photo-{len(photos)+1}.jpg", "bytes": opt_bytes, "mime_type": mime})

            metadata = {
                "activity_name": request.form.get("activity_name", "").strip(),
                "student_name": request.form.get("student_name", "").strip(),
                "school": request.form.get("school", "").strip(),
                "department": request.form.get("department", "").strip(),
                "style": style,
            }
            from ai.config import AIConfig
            from ai.provider import get_ai_provider
            from dataclasses import replace
            from portfolio.content_generator import original_content
            config = AIConfig.from_env()
            use_ai = (not app.config["PUBLIC_MODE"] and config.enabled and config.provider == "gemini"
                      and config.gemini_api_key and request.form.get("mode") == "ai")
            mode = "原文排版"
            if use_ai:
                try:
                    provider = get_ai_provider(replace(config, cache_enabled=False))
                    img_analysis = analyze_photos(photos, ai_provider=provider)
                    content = generate_portfolio_content(reflection, img_analysis, metadata, ai_provider=provider)
                    mode = "Gemini 生成"
                except (RuntimeError, ValueError, OSError):
                    error = "AI 未成功生成，以下 PDF 僅排版你的原文與照片。"
                    content = original_content(reflection, len(photos), metadata)
            else:
                if request.form.get("mode") == "ai":
                    error = "目前無法使用 AI，已保留原文與照片。"
                content = original_content(reflection, len(photos), metadata)
            html = render_portfolio_html(content, photos=photos, style=style)

            job_id = uuid.uuid4().hex
            PORTFOLIO_TMP_DIR.mkdir(parents=True, exist_ok=True)
            pdf_path = PORTFOLIO_TMP_DIR / f"{job_id}.pdf"
            render_info = render_html_to_pdf(html, pdf_path, title=content["title"])
            opt_info = optimize_pdf(pdf_path, max_size_mb=max_size_mb)
            session["jobs"] = (session.get("jobs", []) + [job_id])[-10:]
            result = {
                "mode": mode,
                "job_id": job_id,
                "content": content,
                "renderer": render_info["renderer"],
                **opt_info,
            }

    return render_template("portfolio.html", themes=THEMES, error=error, result=result)


@app.route("/portfolio/preview/<job_id>")
def portfolio_preview(job_id: str):
    if len(job_id) != 32 or not job_id.isalnum() or job_id not in session.get("jobs", []):
        abort(404)
    pdf_path = PORTFOLIO_TMP_DIR / f"{job_id}.pdf"
    if not pdf_path.is_file() or time.time() - pdf_path.stat().st_mtime > 3600:
        abort(404)
    return send_file(pdf_path, mimetype="application/pdf")


@app.route("/portfolio/download/<job_id>")
def portfolio_download(job_id: str):
    if len(job_id) != 32 or not job_id.isalnum() or job_id not in session.get("jobs", []):
        abort(404)
    pdf_path = PORTFOLIO_TMP_DIR / f"{job_id}.pdf"
    if not pdf_path.is_file() or time.time() - pdf_path.stat().st_mtime > 3600:
        abort(404)
    return send_file(pdf_path, mimetype="application/pdf", as_attachment=True, download_name=f"portfolio-{job_id}.pdf")


_LAST_MANUAL_REFRESH_TS = 0.0
MANUAL_REFRESH_COOLDOWN_SECONDS = 300


@app.get("/admin/search")
def search_center():
    return render_template("search_center.html")


@app.get("/api/admin/search")
def search_metrics():
    import hmac
    import json
    import os
    from ai.budget import APIBudgetManager
    from discovery.audit import audit

    expected = os.getenv("ADMIN_UPDATE_TOKEN", "").strip()
    supplied = request.headers.get("X-Admin-Token", "").strip()
    if not expected or not hmac.compare_digest(expected.encode(), supplied.encode()):
        abort(403)
    budget = APIBudgetManager().summary()
    data = DOCS_DIR / "data"
    try:
        rows = json.loads((data / "contests.json").read_text("utf8"))["items"]
        sources = json.loads((data / "status.json").read_text("utf8"))["sources"]
    except (OSError, ValueError, KeyError, TypeError):
        return jsonify(error="資料尚未就緒"), 503
    response = jsonify(budget={k: budget.get(k) for k in (
        "limits", "tavily_daily_searches", "tavily_monthly_credits", "gemini_daily_calls",
        "api_errors", "cache_hits")}, audit=audit(rows),
        sources=[{k: r.get(k) for k in ("name", "last_result", "last_success_at")} for r in sources])
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/admin/refresh", methods=["POST"])
def admin_refresh():
    """受權限與頻率限制保護的手動更新觸發端點。"""
    import os

    global _LAST_MANUAL_REFRESH_TS
    expected_token = os.getenv("ADMIN_UPDATE_TOKEN", "").strip()
    provided_token = request.headers.get("X-Admin-Token", "").strip()
    if not expected_token or provided_token != expected_token:
        return jsonify({"ok": False, "error": "未授權：缺少或錯誤的管理金鑰"}), 403

    now = time.time()
    if now - _LAST_MANUAL_REFRESH_TS < MANUAL_REFRESH_COOLDOWN_SECONDS:
        wait = int(MANUAL_REFRESH_COOLDOWN_SECONDS - (now - _LAST_MANUAL_REFRESH_TS))
        return jsonify({"ok": False, "error": f"觸發過於頻繁，請於 {wait} 秒後再試"}), 429

    _LAST_MANUAL_REFRESH_TS = now
    return jsonify({"ok": True, "message": "已接受手動更新請求"}), 202


DOCS_DIR = Path(__file__).with_name("docs")


@app.route("/dashboard")
def dashboard_page():
    """單一入口：首頁儀表板（真實統計資料）。"""
    return send_file(DOCS_DIR / "dashboard.html")


@app.route("/favorites")
def favorites_page():
    """單一入口：我的收藏與報名追蹤（LocalStorage）。"""
    return send_file(DOCS_DIR / "favorites.html")


@app.route("/calendar")
def calendar_page():
    """單一入口：提供網站內建行事曆頁面（與 GitHub Pages 共用 docs/calendar.html）。"""
    return send_file(DOCS_DIR / "calendar.html")


@app.route("/settings")
def settings_page():
    """單一入口：提供個人設定與升學推薦頁面（與 GitHub Pages 共用 docs/settings.html）。"""
    return send_file(DOCS_DIR / "settings.html")


@app.route("/<any('app.js', 'design-system.css', 'shell.js', 'favorites.js', 'calendar.js', 'recommend.js', 'theme.js', 'style.css', 'manifest.json', 'sw.js'):filename>")
def docs_static_asset(filename: str):
    return send_file(DOCS_DIR / filename)


@app.route("/data/<path:filename>")
def docs_data_file(filename: str):
    # Keep local additions out of the public Pages snapshot.
    if (not app.config["PUBLIC_MODE"] and request.remote_addr in {"127.0.0.1", "::1"}
            and filename in {"contests.json", "contests.ics"}):
        from export import _fetch_all_rows, build_contests_payload, build_ics
        rows = _fetch_all_rows()
        if filename == "contests.json":
            with db.conn() as conn:
                modified = conn.execute("SELECT MAX(updated_at) FROM contests").fetchone()[0]
            response = jsonify(build_contests_payload(rows, generated_at=modified or "未知"))
        else:
            response = app.response_class(build_ics(rows), mimetype="text/calendar")
            response.headers["Content-Disposition"] = "attachment; filename=contests.ics"
        response.headers["Cache-Control"] = "private, no-store"
        return response
    target = (DOCS_DIR / "data" / filename).resolve()
    if not target.is_relative_to((DOCS_DIR / "data").resolve()) or not target.is_file():
        abort(404)
    return send_file(target)


@app.errorhandler(404)
def not_found(_err):
    """自訂 404 頁面，方便使用者返回競賽列表。"""
    return render_template("404.html"), 404


if __name__ == "__main__":
    seed_empty_database()
    app.run(debug=False)
