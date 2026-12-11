"""離線確定性 Mock AI Provider（供無 API Key 時開發與自動化測試使用）。"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from ai.config import AIConfig
from ai.provider import AIProvider
from ai.schemas import AIResponse, TokenUsage


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


class MockAIProvider(AIProvider):
    """不呼叫外部網路的 Mock AI Provider。"""

    def __init__(self, config: AIConfig | None = None) -> None:
        super().__init__(config)
        self.provider_name = "mock"
        self.model_name = "mock-deterministic-v1"

    def _finish(self, key: str, text: str, data: Any, prompt_tokens: int) -> AIResponse:
        comp = _estimate_tokens(text)
        usage = TokenUsage(prompt_tokens=prompt_tokens, completion_tokens=comp, total_tokens=prompt_tokens + comp)
        self._record_usage(usage)
        resp = AIResponse(
            text=text, data=data, provider=self.provider_name, model=self.model_name, cached=False, usage=usage
        )
        self.cache.set(key, resp)
        return resp

    def generate_text(self, prompt: str, system_prompt: str = "") -> AIResponse:
        key = self.cache.make_key(["text", self.model_name, system_prompt, prompt])
        if cached := self.cache.get(key):
            return cached
        text = f"[Mock AI 回應] 已分析 {len(prompt)} 字內容。"
        return self._finish(key, text, None, _estimate_tokens(prompt + system_prompt))

    def generate_json(
        self, prompt: str, system_prompt: str = "", schema: dict[str, Any] | None = None
    ) -> AIResponse:
        key = self.cache.make_key(["json", self.model_name, system_prompt, prompt, schema])
        if cached := self.cache.get(key):
            return cached
        if "學習歷程檔案" in system_prompt or "photo_captions" in system_prompt:
            data = self._mock_portfolio_json()
        else:
            data = self._mock_contest_json(prompt)
        return self._finish(key, json.dumps(data, ensure_ascii=False), data, _estimate_tokens(prompt + system_prompt))

    def analyze_image(
        self, image_bytes: bytes, mime_type: str = "image/jpeg", prompt: str = "", system_prompt: str = ""
    ) -> AIResponse:
        digest = hashlib.sha256(image_bytes).hexdigest()[:10]
        key = self.cache.make_key(["image", self.model_name, digest, mime_type, prompt])
        if cached := self.cache.get(key):
            return cached
        data = {
            "description": f"活動現場紀錄照片（{mime_type}, {len(image_bytes)} bytes, #{digest}），呈現實作與參與過程。",
            "caption": f"活動實作紀錄（圖 #{digest[:4]}）",
            "tags": ["活動紀錄", "實作過程"],
        }
        return self._finish(key, json.dumps(data, ensure_ascii=False), data, 64)

    def analyze_pdf(self, pdf_bytes: bytes, prompt: str = "", system_prompt: str = "") -> AIResponse:
        digest = hashlib.sha256(pdf_bytes).hexdigest()[:10]
        key = self.cache.make_key(["pdf", self.model_name, digest, prompt])
        if cached := self.cache.get(key):
            return cached
        data = self._mock_contest_json(prompt or f"PDF簡章 #{digest}")
        return self._finish(key, json.dumps(data, ensure_ascii=False), data, 128)

    @staticmethod
    def _mock_contest_json(prompt: str) -> dict[str, Any]:
        deadline = None
        if m := re.search(r"截止[^\d]{0,12}(\d{4}-\d{2}-\d{2})", prompt):
            deadline = m.group(1)
        title = "全國升學競賽（Mock 解析）"
        for line in prompt.splitlines():
            clean = line.strip()
            if clean and not clean.startswith(("來源網址", "請分析", "---")):
                title = clean[:80]
                break
        return {
            "title": title,
            "organizer": "主辦單位（待確認）",
            "year": None,
            "level": "未分類",
            "eligibility": None,
            "category": "一般競賽",
            "registration_start": None,
            "deadline": deadline,
            "submission_deadline": None,
            "preliminary_date": None,
            "semifinal_date": None,
            "final_date": None,
            "location": None,
            "fee": None,
            "team_type": None,
            "related_departments": [],
            "related_university_majors": [],
            "admission_tier": "D",
            "admission_basis": None,
            "admission": "尚無法確認正式升學採計，僅供參考，請以當年度簡章為準。",
            "official_url": None,
            "registration_url": None,
            "evidence": prompt[:200],
            "verification_status": "mock_unverified",
        }

    @staticmethod
    def _mock_portfolio_json() -> dict[str, Any]:
        return {
            "title": "專題與競賽參與學習歷程紀錄",
            "subtitle": "實作歷程、問題解決與反思整理",
            "summary": "本紀錄整理參與活動之實際過程與個人反思，內容完全依據使用者提供之素材彙整。",
            "process": "依照活動階段進行規劃、實作測試與團隊討論，逐步修正遭遇之技術與協作問題。",
            "outcomes": "完成階段性實作紀錄，累積實務操作與問題排查經驗。",
            "reflection": "透過本次參與更了解自身強項與不足之處，未來將持續精進相關專業能力。",
            "photo_captions": ["活動實作過程紀錄"],
            "layout_suggestion": "tech",
        }
