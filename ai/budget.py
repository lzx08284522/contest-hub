"""L3: 零付費 API Budget Manager（統一控管 Tavily 與 Gemini 免費額度、快取命中與錯誤統計）。"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone, timedelta
from threading import RLock
from pathlib import Path
from typing import Any


_LOCK = RLock()


class BudgetExceededError(RuntimeError):
    """達到程式端設定的免費額度上限時拋出，避免產生額外費用。"""


class APIBudgetManager:
    """持久化記錄每日／每月 API 用量與錯誤統計。

    注意：程式端用量限制僅為安全防護，不得視為服務商帳單的絕對保證。
    """

    def __init__(
        self,
        state_path: Path | None = None,
        tavily_daily_limit: int | None = None,
        tavily_monthly_limit: int | None = None,
        gemini_daily_limit: int | None = None,
        gemini_task_limit: int | None = None,
    ) -> None:
        self.state_path = state_path or Path(os.getenv("AI_CACHE_DIR", ".ai_cache")) / "api_budget.json"
        self.tavily_daily_limit = tavily_daily_limit if tavily_daily_limit is not None else int(os.getenv("TAVILY_DAILY_CREDIT_LIMIT", "10"))
        self.tavily_monthly_limit = tavily_monthly_limit if tavily_monthly_limit is not None else int(os.getenv("TAVILY_MONTHLY_CREDIT_LIMIT", "300"))
        self.gemini_daily_limit = gemini_daily_limit if gemini_daily_limit is not None else int(os.getenv("AI_DAILY_CALL_LIMIT", "50"))
        self.gemini_task_limit = gemini_task_limit if gemini_task_limit is not None else int(os.getenv("AI_TASK_CALL_LIMIT", "15"))
        self._task_gemini_calls = 0
        self.state = self._load()

    def _default_state(self) -> dict[str, Any]:
        today = datetime.now(timezone(timedelta(hours=8))).date().isoformat()
        month = today[:7]
        return {
            "day": today,
            "month": month,
            "tavily_daily_searches": 0,
            "tavily_monthly_credits": 0,
            "gemini_daily_calls": 0,
            "gemini_prompt_tokens": 0,
            "gemini_completion_tokens": 0,
            "cache_hits": 0,
            "api_errors": 0,
            "last_success_at": None,
        }

    def _load(self) -> dict[str, Any]:
        data = self._default_state()
        if self.state_path.exists():
            try:
                loaded = json.loads(self.state_path.read_text(encoding="utf-8"))
                data.update(loaded)
            except (ValueError, OSError, TypeError) as exc:
                raise BudgetExceededError("額度紀錄無法讀取，暫停外部呼叫") from exc
        today = datetime.now(timezone(timedelta(hours=8))).date().isoformat()
        month = today[:7]
        if data.get("day") != today:
            data["day"] = today
            data["tavily_daily_searches"] = 0
            data["gemini_daily_calls"] = 0
        if data.get("month") != month:
            data["month"] = month
            data["tavily_monthly_credits"] = 0
        return data

    def save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")

        tmp.replace(self.state_path)

    def reserve(self, provider):
        """Charge each network attempt, including retries, before sending."""
        with _LOCK:
            self.state = self._load()
            if provider == "gemini":
                self.check_gemini()
                self._task_gemini_calls += 1
                self.state["gemini_daily_calls"] += 1
            elif provider == "tavily":
                self.check_tavily()
                self.state["tavily_daily_searches"] += 1
                self.state["tavily_monthly_credits"] += 1
            else:
                raise ValueError(provider)
            self.save()

    def success(self, usage=None):
        with _LOCK:
            self.state = self._load()
            if usage:
                self.state["gemini_prompt_tokens"] += usage.prompt_tokens
                self.state["gemini_completion_tokens"] += usage.completion_tokens
            self.state["last_success_at"] = datetime.now(timezone.utc).isoformat()
            self.save()

    def check_tavily(self, credits: int = 1) -> None:
        if self.state["tavily_daily_searches"] + credits > self.tavily_daily_limit:
            raise BudgetExceededError(f"已達 Tavily 每日免費額度上限（{self.tavily_daily_limit} 點）")
        if self.state["tavily_monthly_credits"] + credits > self.tavily_monthly_limit:
            raise BudgetExceededError(f"已達 Tavily 每月免費額度上限（{self.tavily_monthly_limit} 點）")

    def record_tavily(self, credits: int = 1) -> None:
        self.state["tavily_daily_searches"] += credits
        self.state["tavily_monthly_credits"] += credits
        self.state["last_success_at"] = datetime.now(timezone.utc).isoformat()
        self.save()

    def check_gemini(self) -> None:
        if self.state["gemini_daily_calls"] + 1 > self.gemini_daily_limit:
            raise BudgetExceededError(f"已達 Gemini 每日呼叫上限（{self.gemini_daily_limit} 次）")
        if self._task_gemini_calls + 1 > self.gemini_task_limit:
            raise BudgetExceededError(f"已達單次任務 Gemini 呼叫上限（{self.gemini_task_limit} 次）")

    def record_gemini(self, prompt_tokens: int = 0, completion_tokens: int = 0) -> None:
        self._task_gemini_calls += 1
        self.state["gemini_daily_calls"] += 1
        self.state["gemini_prompt_tokens"] += max(0, int(prompt_tokens))
        self.state["gemini_completion_tokens"] += max(0, int(completion_tokens))
        self.state["last_success_at"] = datetime.now(timezone.utc).isoformat()
        self.save()

    def record_cache_hit(self) -> None:
        with _LOCK:
            self.state = self._load()
            self.state["cache_hits"] += 1
            self.save()

    def record_error(self) -> None:
        with _LOCK:
            self.state = self._load()
            self.state["api_errors"] += 1
            self.save()

    def summary(self) -> dict[str, Any]:
        return {
            **self.state,
            "limits": {
                "tavily_daily": self.tavily_daily_limit,
                "tavily_monthly": self.tavily_monthly_limit,
                "gemini_daily": self.gemini_daily_limit,
                "gemini_task": self.gemini_task_limit,
            },
        }
