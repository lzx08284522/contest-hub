"""PDF 簡章解析器（支援文字型 PDF 與掃描型 PDF 的 AI 備援解析）。"""

from __future__ import annotations

from typing import Any

from ai.prompts import CONTEST_ANALYSIS_SYSTEM_PROMPT
from ai.provider import AIProvider


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """嘗試使用 PyMuPDF 擷取 PDF 文字；若未安裝或為掃描檔則回傳空字串。"""
    if not pdf_bytes:
        return ""
    try:
        import fitz  # type: ignore

        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        pages = [page.get_text("text").strip() for page in doc]
        doc.close()
        return "\n".join(p for p in pages if p)
    except Exception:
        return ""


def parse_pdf_brochure(
    pdf_bytes: bytes,
    ai_provider: AIProvider | None = None,
    source_url: str = "",
) -> dict[str, Any]:
    """解析 PDF 簡章：先擷取文字，若為掃描型 PDF（文字過少）則改用 AI 多模態備援。"""
    text = extract_pdf_text(pdf_bytes)
    is_scanned_fallback = len(text.strip()) < 30

    if is_scanned_fallback and ai_provider is not None:
        resp = ai_provider.analyze_pdf(
            pdf_bytes,
            prompt=f"來源網址：{source_url}\n這可能是掃描型簡章，請擷取競賽資訊並輸出 JSON。",
            system_prompt=CONTEST_ANALYSIS_SYSTEM_PROMPT,
        )
        return {
            "mode": "ai_pdf_fallback",
            "text": text,
            "data": resp.data or {},
        }

    return {
        "mode": "text_extracted",
        "text": text,
        "data": {},
    }
