"""AI + Rule-Based 混合競賽分析與智慧去重模組。"""

from __future__ import annotations

import re
from typing import Any

import rules
from discovery.lifecycle import lifecycle
from ai.prompts import CONTEST_ANALYSIS_SYSTEM_PROMPT, build_contest_analysis_prompt
from ai.provider import AIProvider, get_ai_provider
from parsers.html_parser import extract_stage_dates


def _normalize_text(s: str | None) -> str:
    if not s:
        return ""
    cleaned = re.sub(r"[\s\-_/（）()【】\[\]：:，,。．.]+", "", str(s).lower())
    return cleaned


def compute_contest_fingerprint(item: dict[str, Any]) -> str:
    """依競賽名稱、主辦單位與年度產生去重指紋（不只比對 URL）。"""
    title = _normalize_text(item.get("title"))
    organizer = _normalize_text(item.get("organizer"))
    year = str(item.get("year") or "")
    return f"{year}|{organizer[:12]}|{title[:36]}"


def deduplicate_contests(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """合併重複競賽，保留人工校對資料（deadline_source=manual）最高優先權。"""
    merged: dict[str, dict[str, Any]] = {}
    for raw in items:
        item = dict(raw)
        fp = compute_contest_fingerprint(item)
        if fp not in merged:
            merged[fp] = item
            continue
        existing = merged[fp]
        # manual 永遠優先
        if existing.get("deadline_source") == "manual":
            for k, v in item.items():
                if not existing.get(k) and v:
                    existing[k] = v
        elif item.get("deadline_source") == "manual":
            for k, v in existing.items():
                if not item.get(k) and v:
                    item[k] = v
            merged[fp] = item
        else:
            for k, v in item.items():
                if not existing.get(k) and v:
                    existing[k] = v
    return list(merged.values())


class ContestAnalyzer:
    """結合 AI 與 rules.py 的混合分析器，嚴格執行 A/B/C/D 升學價值分級規則。"""

    def __init__(self, ai_provider: AIProvider | None = None) -> None:
        self.ai_provider = ai_provider or get_ai_provider()

    def analyze(self, raw_text: str, source_url: str = "", title_hint: str = "") -> dict[str, Any]:
        stage_dates = extract_stage_dates(raw_text)
        prompt = build_contest_analysis_prompt(raw_text, source_url=source_url)
        ai_resp = self.ai_provider.generate_json(prompt, system_prompt=CONTEST_ANALYSIS_SYSTEM_PROMPT)
        data = dict(ai_resp.data or {})

        title = data.get("title") or title_hint or "未命名競賽"
        data["title"] = title
        data["category"] = rules.classify_category(raw_text)

        # 補齊規則解析到的明確階段日期（絕不以公告日覆蓋）
        data.update(stage_dates)
        evidence = {}
        for line in raw_text.splitlines():
            for key, value in extract_stage_dates(line).items():
                if value and stage_dates[key] == value:
                    evidence.setdefault(key, []).append(line)
        for field in ("eligibility", "awards", "award", "admission_basis", "admission"):
            claim = data.get(field)
            if not isinstance(claim, str) or not claim.strip() or claim not in raw_text:
                data[field] = None
            else:
                evidence[field] = [claim]
        data["evidence"] = evidence

        # 搜尋摘要與未核驗文件不能證明正式採計。
        data["levels"], data["level_reason"] = rules.classify_levels_with_reason(raw_text)
        data["level"] = rules.derive_level_from_levels(data["levels"])
        data["electronics_related"] = rules.is_electronics_related(raw_text)
        if re.search("學習歷程|備審資料|多元表現", raw_text):
            tier = "B"
        elif re.search("能力培養|科系探索|實作訓練", raw_text):
            tier = "C"
        else:
            tier = "D"
        data["admission_tier"] = tier
        data["admission_guidance"] = rules.admission_notes_by_level(raw_text, data["levels"])

        data["official_url"] = source_url or None
        data["last_verified_at"] = None
        data["verification_status"] = "unverified"
        data.update(lifecycle(data))
        return data
