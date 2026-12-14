"""學習歷程 HTML/CSS 版型引擎（支援科技工程風、極簡風、正式學術風，A4 繁體中文）。"""

from __future__ import annotations

import base64
from typing import Any

from jinja2 import Environment

THEMES: dict[str, dict[str, str]] = {
    "tech": {
        "name": "科技工程風",
        "accent": "#0d6efd",
        "bg": "#f8fafc",
        "header_bg": "#0f172a",
        "header_fg": "#ffffff",
        "font": "'Noto Sans TC', 'Microsoft JhengHei', sans-serif",
    },
    "minimal": {
        "name": "極簡風",
        "accent": "#334155",
        "bg": "#ffffff",
        "header_bg": "#f1f5f9",
        "header_fg": "#0f172a",
        "font": "'Noto Sans TC', 'Microsoft JhengHei', sans-serif",
    },
    "academic": {
        "name": "正式學術風",
        "accent": "#1e3a5f",
        "bg": "#ffffff",
        "header_bg": "#1e3a5f",
        "header_fg": "#ffffff",
        "font": "'Noto Serif TC', 'PMingLiU', 'Microsoft JhengHei', serif",
    },
}

HTML_TEMPLATE = Environment(autoescape=True).from_string("""<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<title>{{ content.title }}</title>
<style>
  @page { size: A4; margin: 18mm 16mm; @bottom-right { content: "第 " counter(page) " / " counter(pages) " 頁"; font-size: 10pt; color: #64748b; } }
  body { font-family: {{ theme.font | safe }}; background: {{ theme.bg }}; color: #1e293b; line-height: 1.7; margin: 0; }
  .cover { background: {{ theme.header_bg }}; color: {{ theme.header_fg }}; padding: 28px 24px; border-radius: 8px; margin-bottom: 20px; }
  .cover h1 { margin: 0 0 8px 0; font-size: 22pt; }
  .cover p { margin: 4px 0; opacity: 0.9; }
  section { margin-bottom: 18px; page-break-inside: avoid; }
  h2 { color: {{ theme.accent }}; border-bottom: 2px solid {{ theme.accent }}; padding-bottom: 4px; font-size: 14pt; }
  .photo-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
  .photo-card { border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px; background: #fff; page-break-inside: avoid; }
  .photo-card img { width: 100%; max-height: 220px; object-fit: cover; border-radius: 4px; }
  .caption { font-size: 9.5pt; color: #475569; margin-top: 6px; }
</style>
</head>
<body>
  <div class="cover">
    <h1>{{ content.title }}</h1>
    <p>{{ content.subtitle }}</p>
    {% if content.school or content.department or content.author %}
    <p>{{ content.school }} {{ content.department }} {{ content.author }}</p>
    {% endif %}
  </div>
  {% if content.summary %}<section><h2>一、活動摘要</h2><p>{{ content.summary }}</p></section>{% endif %}
  {% if content.process %}<section><h2>二、活動過程與實作</h2><p>{{ content.process }}</p></section>{% endif %}
  {% if content.outcomes %}<section><h2>三、學習成果</h2><p>{{ content.outcomes }}</p></section>{% endif %}
  {% if content.reflection %}<section><h2>四、心得與反思</h2><p>{{ content.reflection }}</p></section>{% endif %}
  {% if photo_items %}
  <section>
    <h2>五、活動照片紀錄</h2>
    <div class="photo-grid">
      {% for p in photo_items %}
      <div class="photo-card">
        <img src="data:{{ p.mime_type }};base64,{{ p.b64 }}" alt="{{ p.caption }}">
        <div class="caption">{{ p.caption }}</div>
      </div>
      {% endfor %}
    </div>
  </section>
  {% endif %}
</body>
</html>""")


def render_portfolio_html(
    content: dict[str, Any],
    photos: list[dict[str, Any]] | None = None,
    style: str = "tech",
) -> str:
    theme = THEMES.get(style, THEMES["tech"])
    captions = content.get("photo_captions") or []
    photo_items = []
    for idx, p in enumerate(photos or []):
        raw = p.get("bytes", b"")
        photo_items.append(
            {
                "mime_type": p.get("mime_type", "image/jpeg"),
                "b64": base64.b64encode(raw).decode("ascii") if raw else "",
                "caption": captions[idx] if idx < len(captions) else p.get("caption", f"圖 {idx + 1}"),
            }
        )
    return HTML_TEMPLATE.render(content=content, theme=theme, photo_items=photo_items)
