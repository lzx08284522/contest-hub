"""動態產生全台升學競賽搜尋關鍵字（支援民國年與西元年）。"""

from __future__ import annotations

from datetime import date

LEVELS = ["國中", "高中", "高職", "技術型高中"]

CATEGORIES = [
    "全國技藝競賽",
    "科學展覽",
    "專題製作",
    "創意發明",
    "電子電機",
    "程式設計",
    "AI 人工智慧",
    "機器人",
    "數學 自然科學",
    "語文競賽",
    "音樂 美術",
    "公益 創業",
    "國際競賽 台灣學生",
]

DEPARTMENTS = ["電子科", "電機科", "資訊科", "機械科", "商業經營科"]


def to_minguo_year(western_year: int) -> int:
    return western_year - 1911


def build_queries(
    year: int | None = None,
    levels: list[str] | None = None,
    categories: list[str] | None = None,
    departments: list[str] | None = None,
    max_queries: int = 24,
) -> list[str]:
    """依年度（西元與民國）、學制、類別與科系產生去重後的搜尋關鍵字清單。"""
    target_year = year or date.today().year
    minguo = to_minguo_year(target_year)

    selected_levels = levels or LEVELS
    selected_categories = categories or CATEGORIES
    selected_departments = departments or []

    queries: list[str] = []
    seen: set[str] = set()

    def _add(q: str) -> None:
        clean = " ".join(q.split())
        if clean and clean not in seen and len(queries) < max_queries:
            seen.add(clean)
            queries.append(clean)

    # 1. 年度（民國+西元）× 類別 × 官方簡章
    for cat in selected_categories:
        _add(f"{minguo}年 {cat} 簡章 報名 台灣")
        _add(f"{target_year} {cat} 競賽 報名截止")

    # 2. 學制 × 升學競賽
    for lv in selected_levels:
        _add(f"{minguo}年 全國 {lv} 競賽 簡章")
        _add(f"{target_year} {lv} 升學 競賽 報名")

    # 3. 特定科系
    for dept in selected_departments:
        _add(f"{minguo}年 {dept} 專題 競賽 簡章")

    return queries
