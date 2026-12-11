"""Stage I: AI 學習歷程 PDF 產生器模組。"""

from portfolio.content_generator import generate_portfolio_content
from portfolio.image_analyzer import analyze_photos
from portfolio.image_optimizer import optimize_image
from portfolio.layout_engine import THEMES, render_portfolio_html
from portfolio.pdf_optimizer import optimize_pdf
from portfolio.pdf_renderer import render_html_to_pdf

__all__ = [
    "THEMES",
    "analyze_photos",
    "generate_portfolio_content",
    "optimize_image",
    "optimize_pdf",
    "render_html_to_pdf",
    "render_portfolio_html",
]
