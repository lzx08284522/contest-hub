"""Stage H: 行事曆事件色標轉換與個人化競賽推薦引擎。"""

from __future__ import annotations

from datetime import date
from typing import Any

EVENT_COLORS = {
    "registration_start": {"color": "#0d6efd", "label": "報名開始"},      # 藍色
    "deadline": {"color": "#dc3545", "label": "報名截止"},                # 紅色
    "submission_deadline": {"color": "#ffc107", "label": "作品繳交"},     # 黃色
    "competition_date": {"color": "#198754", "label": "正式比賽"},        # 綠色
    "preliminary_date": {"color": "#6f42c1", "label": "初賽"},            # 紫色
    "semifinal_date": {"color": "#6f42c1", "label": "複賽"},              # 紫色
    "final_date": {"color": "#6f42c1", "label": "決賽"},                  # 紫色
}


def build_calendar_events(contests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """只將已確認日期的競賽欄位轉成行事曆事件清單，附帶穩定 Event ID 與顏色。"""
    events: list[dict[str, Any]] = []
    for c in contests:
        cid = c.get("id") or c.get("url") or c.get("title")
        for field, meta in EVENT_COLORS.items():
            dt = c.get(field)
            if not dt or not isinstance(dt, str) or len(dt) < 10:
                continue
            events.append(
                {
                    "event_id": f"contest-{cid}-{field}",
                    "contest_id": c.get("id"),
                    "title": f"[{meta['label']}] {c.get('title', '')}",
                    "date": dt[:10],
                    "type": field,
                    "type_label": meta["label"],
                    "color": meta["color"],
                    "level": c.get("level") or "未分類",
                    "levels": c.get("levels") or [],
                    "category": c.get("category") or "一般競賽",
                    "url": c.get("registration_url") or c.get("url") or "",
                    "organizer": c.get("organizer") or "",
                    "summary": c.get("summary") or "",
                }
            )
    events.sort(key=lambda e: (e["date"], e["title"]))
    return events


def recommend_contests(
    contests: list[dict[str, Any]],
    profile: dict[str, Any],
    today: date | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """依學制、科別、目標科系、興趣與報名狀態推薦競賽，並產出具體推薦理由。"""
    ref_today = today or date.today()
    user_level = (profile.get("level") or "").strip()
    user_dept = (profile.get("department") or "").strip()
    target_major = (profile.get("target_major") or "").strip()
    interests = [s.strip() for s in (profile.get("interests") or []) if str(s).strip()]

    scored: list[tuple[int, dict[str, Any]]] = []
    for c in contests:
        score = 0
        reasons: list[str] = []

        levels = c.get("levels") or []
        level_str = c.get("level") or ""
        if user_level and (user_level in levels or user_level in level_str or "皆可" in level_str or "跨學制" in level_str):
            score += 40
            reasons.append(f"符合你的學制（{user_level}）")

        text_blob = f"{c.get('title', '')} {c.get('category', '')} {c.get('summary', '')}"
        if user_dept and (user_dept in text_blob or (user_dept in {"電子科", "電機科", "資訊科"} and c.get("electronics_related") == "是")):
            score += 30
            reasons.append(f"與你的科別（{user_dept}）高度相關")

        if target_major and target_major in text_blob:
            score += 20
            reasons.append(f"有助於目標科系（{target_major}）升學準備")

        for kw in interests:
            if kw in text_blob:
                score += 15
                reasons.append(f"符合你的興趣關鍵字「{kw}」")
                break

        deadline = c.get("deadline")
        if deadline:
            try:
                days_left = (date.fromisoformat(deadline[:10]) - ref_today).days
                if days_left >= 0:
                    score += 20
                    reasons.append(f"目前開放報名中（距離截止尚餘 {days_left} 天）")
                else:
                    score -= 30
            except ValueError:
                pass

        if score > 0 and reasons:
            item = dict(c)
            item["recommend_score"] = score
            item["recommend_reasons"] = reasons
            scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:limit]]
