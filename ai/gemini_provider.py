"""Gemini API Provider（支援文字、JSON 結構化輸出、圖片與 PDF 多模態分析）。"""

from __future__ import annotations

import base64
import hashlib
import json
import time
from typing import Any

import requests

from ai.budget import APIBudgetManager
from ai.config import AIConfig
from ai.provider import AIProvider
from ai.schemas import AIResponse, TokenUsage


class GeminiAIProvider(AIProvider):
    """透過 Gemini REST API 呼叫官方模型，支援 Timeout、Retry、限流、快取與 Token 統計。"""

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, config: AIConfig | None = None) -> None:
        super().__init__(config)
        self.budget = APIBudgetManager(self.config.cache_dir / "api_budget.json")
        self.provider_name = "gemini"
        self.model_name = self.config.gemini_model

    def _endpoint(self) -> str:
        return f"{self.BASE_URL}/{self.model_name}:generateContent"

    def _request(
        self, parts: list[dict[str, Any]], system_prompt: str = "", expect_json: bool = False
    ) -> AIResponse:
        if not self.config.gemini_api_key:
            raise ValueError("缺少 GEMINI_API_KEY，無法呼叫 Gemini API")

        payload: dict[str, Any] = {"contents": [{"role": "user", "parts": parts}]}
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}
        if expect_json:
            payload["generationConfig"] = {"responseMimeType": "application/json"}

        last_error: Exception | None = None
        for attempt in range(1, self.config.max_retries + 1):
            self.rate_limiter.acquire()
            self.budget.reserve("gemini")
            try:
                resp = requests.post(
                    self._endpoint(),
                    headers={"x-goog-api-key": self.config.gemini_api_key, "Content-Type": "application/json"},
                    json=payload,
                    timeout=self.config.timeout_seconds,
                )
                if resp.status_code in {429, 500, 502, 503, 504} and attempt < self.config.max_retries:
                    self.budget.record_error()
                    time.sleep(min(2 ** (attempt - 1), 8))
                    continue
                resp.raise_for_status()
                body = resp.json()
                text = self._extract_text(body)
                usage = self._extract_usage(body)
                self.budget.success(usage)
                self._record_usage(usage)
                parsed_data = self._parse_json_text(text) if expect_json else None
                return AIResponse(
                    text=text, data=parsed_data, provider=self.provider_name,
                    model=self.model_name, cached=False, usage=usage
                )
            except Exception as exc:
                self.budget.record_error()
                last_error = exc
                status = getattr(getattr(exc, "response", None), "status_code", None)
                if status and status < 500 and status not in (408, 429):
                    break
                if attempt < self.config.max_retries:
                    time.sleep(min(2 ** (attempt - 1), 8))

        raise RuntimeError("Gemini API 呼叫失敗") from last_error

    @staticmethod
    def _extract_text(body: dict[str, Any]) -> str:
        candidates = body.get("candidates") or []
        if not candidates:
            return ""
        parts = (candidates[0].get("content") or {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts if isinstance(p, dict))

    @staticmethod
    def _extract_usage(body: dict[str, Any]) -> TokenUsage:
        meta = body.get("usageMetadata") or {}
        return TokenUsage(
            prompt_tokens=int(meta.get("promptTokenCount", 0)),
            completion_tokens=int(meta.get("candidatesTokenCount", 0)),
            total_tokens=int(meta.get("totalTokenCount", 0)),
        )

    @staticmethod
    def _parse_json_text(text: str) -> Any:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].strip()
        return json.loads(cleaned)

    def generate_text(self, prompt: str, system_prompt: str = "") -> AIResponse:
        key = self.cache.make_key(["gemini-text", self.model_name, system_prompt, prompt])
        if cached := self.cache.get(key):
            return cached
        resp = self._request([{"text": prompt}], system_prompt=system_prompt, expect_json=False)
        self.cache.set(key, resp)
        return resp

    def generate_json(
        self, prompt: str, system_prompt: str = "", schema: dict[str, Any] | None = None
    ) -> AIResponse:
        key = self.cache.make_key(["gemini-json", self.model_name, system_prompt, prompt, schema])
        if cached := self.cache.get(key):
            return cached
        resp = self._request([{"text": prompt}], system_prompt=system_prompt, expect_json=True)
        self.cache.set(key, resp)
        return resp

    def analyze_image(
        self, image_bytes: bytes, mime_type: str = "image/jpeg", prompt: str = "", system_prompt: str = ""
    ) -> AIResponse:
        digest = hashlib.sha256(image_bytes).hexdigest()
        key = self.cache.make_key(["gemini-image", self.model_name, digest, mime_type, prompt])
        if cached := self.cache.get(key):
            return cached
        encoded = base64.b64encode(image_bytes).decode("ascii")
        parts = [
            {"inlineData": {"mimeType": mime_type, "data": encoded}},
            {"text": prompt or "請分析這張圖片並輸出 JSON。"},
        ]
        resp = self._request(parts, system_prompt=system_prompt, expect_json=True)
        self.cache.set(key, resp)
        return resp

    def analyze_pdf(self, pdf_bytes: bytes, prompt: str = "", system_prompt: str = "") -> AIResponse:
        digest = hashlib.sha256(pdf_bytes).hexdigest()
        key = self.cache.make_key(["gemini-pdf", self.model_name, digest, prompt])
        if cached := self.cache.get(key):
            return cached
        encoded = base64.b64encode(pdf_bytes).decode("ascii")
        parts = [
            {"inlineData": {"mimeType": "application/pdf", "data": encoded}},
            {"text": prompt or "請解析這份 PDF 簡章並輸出 JSON。"},
        ]
        resp = self._request(parts, system_prompt=system_prompt, expect_json=True)
        self.cache.set(key, resp)
        return resp
