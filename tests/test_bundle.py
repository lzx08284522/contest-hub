import pytest

from parsers.bundle import parse_bundle


def test_attachment_states():
    fitz = pytest.importorskip("fitz")
    with fitz.open() as doc:
        doc.new_page().insert_text((30, 30), "Contest guidelines")
        data = doc.tobytes()
    base = "https://example.edu.tw/"
    result = parse_bundle("""
        <a href="/get?id=1">簡章</a><a href="bad.PDF">PDF</a>
        <a href="a.zip">附件</a><a href="x.docx">文件</a>
        <a href="javascript:void(0)">附件</a><a href="bad.PDF">PDF</a>
        """, base, {base+"get?id=1": data, base+"bad.PDF": b"%PDF-invalid",
                    base+"a.zip": b"PK"})
    items = result["attachments"]
    assert [a["status"] for a in items] == ["parsed", "needs_review", "unsupported", "pending"]
    assert "guidelines" in items[0]["text"]
