"""Parse an announcement and supplied attachments without implicit network or AI calls."""
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from parsers.html_parser import extract_stage_dates, parse_announcement_html
from parsers.pdf_parser import extract_pdf_text


def parse_bundle(html, url, files):
    page = parse_announcement_html(html, url)
    page["url"] = url
    attachments = {}
    for anchor in BeautifulSoup(html, "html.parser").select("a[href]"):
        link = urljoin(url, anchor["href"].strip())
        parsed = urlsplit(link)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username:
            continue
        label = anchor.get_text(" ", strip=True)
        suffix = parsed.path.lower()
        if not (suffix.endswith((".pdf", ".doc", ".docx", ".odt", ".zip"))
                or anchor.has_attr("download") or "簡章" in label or "附件" in label):
            continue
        if link in attachments:
            continue
        item = attachments[link] = dict(url=link, label=label, status="pending")
        if link not in files:
            continue
        data = files[link]
        if len(data) > 8 * 1024 * 1024:
            item["status"] = "too_large"
        elif not data.startswith(b"%PDF-"):
            item["status"] = "unsupported"
        else:
            text = extract_pdf_text(data)
            item.update(text=text, stages=extract_stage_dates(text),
                        status="parsed" if text.strip() else "needs_review")
    page["attachments"] = list(attachments.values())
    return page
