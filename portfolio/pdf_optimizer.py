"""PDF 驗證與最佳化模組（預設目標 4 MB，如實回報實際檔案大小，不假裝成功）。"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def optimize_pdf(pdf_path: Path, max_size_mb: float = 4.0) -> dict[str, Any]:
    """使用 PyMuPDF 壓縮 PDF（若有安裝），並檢查是否符合指定檔案大小限制。"""
    max_bytes = int(max(0.5, max_size_mb) * 1024 * 1024)
    optimized = False
    page_count = 1

    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        page_count = len(doc)
        tmp_path = pdf_path.with_suffix(".opt.pdf")
        doc.save(str(tmp_path), garbage=4, deflate=True, clean=True)
        doc.close()
        if tmp_path.stat().st_size <= pdf_path.stat().st_size:
            tmp_path.replace(pdf_path)
            optimized = True
        else:
            tmp_path.unlink(missing_ok=True)
    except Exception:
        pass

    actual_bytes = pdf_path.stat().st_size
    actual_mb = round(actual_bytes / (1024 * 1024), 3)
    within_limit = actual_bytes <= max_bytes

    return {
        "path": str(pdf_path),
        "actual_bytes": actual_bytes,
        "actual_mb": actual_mb,
        "max_size_mb": max_size_mb,
        "within_limit": within_limit,
        "optimized": optimized,
        "page_count": page_count,
    }
