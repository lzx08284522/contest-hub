"""L12: API Health Check 工具（預設僅檢查設定，不消耗 API 額度；加上 --live 才執行最小煙霧測試）。"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from ai.budget import APIBudgetManager
from ai.config import AIConfig


def _mask_status(val: str | None) -> str:
    if not val or not val.strip():
        return "MISSING"
    return f"SET (len={len(val.strip())})"


def run_health_check(live: bool = False) -> int:
    try:
        from dotenv import load_dotenv

        load_dotenv(override=False)
    except Exception:
        pass

    cfg = AIConfig.from_env()
    budget = APIBudgetManager()
    cred_file = Path(os.getenv("GOOGLE_OAUTH_CREDENTIALS_FILE", "credentials.json"))
    tok_file = Path(os.getenv("GOOGLE_OAUTH_TOKEN_FILE", "token.json"))

    print("=== Contest Hub API Health Check (零金鑰外洩模式) ===")
    print(f"AI_ENABLED            : {cfg.enabled}")
    print(f"AI_PROVIDER           : {cfg.provider}")
    print(f"GEMINI_MODEL          : {cfg.gemini_model}")
    print(f"GEMINI_API_KEY        : {_mask_status(os.getenv('GEMINI_API_KEY'))}")
    print(f"SEARCH_PROVIDER       : {os.getenv('SEARCH_PROVIDER', 'mock')}")
    print(f"TAVILY_API_KEY        : {_mask_status(os.getenv('TAVILY_API_KEY'))}")
    print(f"CALDAV_ENABLED        : {os.getenv('CALDAV_ENABLED', 'false')}")
    print(f"OAUTH credentials.json: {'EXISTS' if cred_file.exists() else 'MISSING'}")
    print(f"OAUTH token.json      : {'EXISTS' if tok_file.exists() else 'MISSING'}")
    print(f"API Budget Summary    : {budget.summary()}")

    if not live:
        print("模式：config-only（未消耗任何外部 API 額度）。如需真實測試請加上 --live。")
        return 0

    exit_code = 0
    if os.getenv("TAVILY_API_KEY", "").strip():
        try:
            from discovery.tavily_provider import TavilySearchProvider

            res = TavilySearchProvider(os.getenv("TAVILY_API_KEY", ""), budget=budget).search("台灣 高中 科學展覽", num_results=1)
            print(f"[LIVE] Tavily basic search: PASS ({len(res)} result)")
        except Exception as exc:
            print(f"[LIVE] Tavily basic search: FAIL ({exc})")
            exit_code = 1
    else:
        print("[LIVE] Tavily: BLOCKED (缺少 TAVILY_API_KEY)")

    if os.getenv("GEMINI_API_KEY", "").strip():
        try:
            from ai.gemini_provider import GeminiAIProvider

            res = GeminiAIProvider(cfg).generate_text("請回覆 OK")
            print(f"[LIVE] Gemini generate_text: PASS (tokens={res.usage.total_tokens})")
        except Exception as exc:
            print(f"[LIVE] Gemini generate_text: FAIL ({exc})")
            exit_code = 1
    else:
        print("[LIVE] Gemini: BLOCKED (缺少 GEMINI_API_KEY)")

    return exit_code


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Contest Hub API Health Check")
    parser.add_argument("--live", action="store_true", help="執行最小真實 API 煙霧測試（會消耗極少量免費額度）")
    args = parser.parse_args()
    sys.exit(run_health_check(live=args.live))
