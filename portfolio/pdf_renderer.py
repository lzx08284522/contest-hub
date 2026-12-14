"""PDF 渲染模組（優先使用 Playwright Chromium；未安裝時提供基本 PDF 備援並如實回報）。"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def _build_minimal_fallback_pdf(title: str) -> bytes:
    """產生合法的最小單頁 PDF 檔案（供未安裝 Playwright Chromium 環境測試與備援）。"""
    safe_title = title.encode("ascii", errors="ignore").decode("ascii") or "Contest Hub Portfolio"
    stream = f"BT /F1 14 Tf 50 760 Td ({safe_title}) Tj ET\n".encode("ascii")
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"endstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def render_html_to_pdf(html: str, output_path: Path, title: str = "Portfolio") -> dict[str, Any]:
    """將 HTML 渲染成 A4 PDF；回傳渲染引擎名稱與檔案大小。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright  # type: ignore

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(java_script_enabled=False)
            page.route("**/*", lambda route: route.abort())
            page.set_content(html, wait_until="load")
            page.pdf(path=str(output_path), format="A4", print_background=True)
            browser.close()
        return {"renderer": "playwright_chromium", "size_bytes": output_path.stat().st_size}
    except Exception:
        pdf_bytes = _build_minimal_fallback_pdf(title)
        output_path.write_bytes(pdf_bytes)
        return {"renderer": "fallback_basic_pdf", "size_bytes": len(pdf_bytes)}
