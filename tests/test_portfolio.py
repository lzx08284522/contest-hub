"""Stage I: AI 學習歷程 PDF 產生器測試。"""

from __future__ import annotations

import io
from pathlib import Path

from ai.config import AIConfig
from ai.mock_provider import MockAIProvider
from portfolio import (
    analyze_photos,
    generate_portfolio_content,
    optimize_pdf,
    render_html_to_pdf,
    render_portfolio_html,
)


def test_portfolio_pipeline_generates_valid_pdf(tmp_path: Path):
    ai = MockAIProvider(AIConfig(cache_enabled=False))
    photos = [{"filename": "demo.jpg", "bytes": b"\xff\xd8\xff\xe0fakeimg", "mime_type": "image/jpeg"}]
    analyzed = analyze_photos(photos, ai_provider=ai)
    assert len(analyzed) == 1

    content = generate_portfolio_content(
        "我參加了電子科專題實作，學會了除錯與團隊分工。",
        analyzed,
        metadata={"activity_name": "電子科專題實作", "style": "academic"},
        ai_provider=ai,
    )
    html = render_portfolio_html(content, photos=photos, style="academic")
    assert "電子科專題實作" in html
    assert "Noto Serif TC" in html

    out_pdf = tmp_path / "out.pdf"
    r_info = render_html_to_pdf(html, out_pdf, title=content["title"])
    assert out_pdf.exists()
    assert out_pdf.read_bytes().startswith(b"%PDF-")

    opt = optimize_pdf(out_pdf, max_size_mb=4.0)
    assert opt["within_limit"] is True
    assert 0 < opt["actual_bytes"] <= r_info["size_bytes"]


def test_flask_portfolio_route_post_and_download(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    resp_get = client.get("/portfolio")
    assert resp_get.status_code == 200

    from PIL import Image
    photo = io.BytesIO()
    Image.new("RGB", (48, 36), "blue").save(photo, "JPEG")
    photo.seek(0)
    resp_post = client.post(
        "/portfolio",
        data={
            "reflection": "這次參與全國專題競賽讓我學習到電路設計與時間管理。",
            "activity_name": "全國專題競賽",
            "style": "tech",
            "max_size_mb": "4.0",
            "ai_consent": "on",
            "photos": (photo, "work.jpg"),
        },
        content_type="multipart/form-data",
    )
    assert resp_post.status_code == 200
    assert "下載 PDF" in resp_post.get_data(as_text=True)
