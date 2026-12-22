"""Compiles the ExpenseWise web application with the standalone 3D SVG symbol logo."""

from __future__ import annotations

import base64
from pathlib import Path

FRONTEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = FRONTEND_DIR.parents[1]
LOGO_PATH = PROJECT_ROOT / "assets" / "expensewise_logo.svg"
CSS_PATH = FRONTEND_DIR / "styles_50.css"
HTML_PATH = FRONTEND_DIR / "template_50.html"
JS_PATH = FRONTEND_DIR / "app_50.js"


def load_logo_svg() -> str:
    """Read the standalone 3D geometric symbol SVG logo."""
    return LOGO_PATH.read_text(encoding="utf-8").strip()


def get_favicon_data_uri() -> str:
    """Encode the standalone 3D SVG logo as a browser tab icon data URI."""
    encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def build_expensewise_html() -> str:
    """Compile the upload-first, beginner-friendly ExpenseWise web application."""
    logo_uri = get_favicon_data_uri()
    logo_img = (
        f'<img src="{logo_uri}" alt="ExpenseWise" '
        'aria-label="ExpenseWise 3D Symbol" '
        'style="width:100%;height:100%;display:block;object-fit:contain;" />'
    )
    css_code = CSS_PATH.read_text(encoding="utf-8")
    html_body = HTML_PATH.read_text(encoding="utf-8").replace("__LOGO_SVG__", logo_img)
    js_code = JS_PATH.read_text(encoding="utf-8")

    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="utf-8" />\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        "  <title>ExpenseWise — Personal Expense Analytics &amp; Spending Forecast</title>\n"
        f"  <style>{css_code}</style>\n"
        "</head>\n"
        "<body>\n"
        f"{html_body}\n"
        f"  <script>{js_code}</script>\n"
        "</body>\n"
        "</html>\n"
    )
