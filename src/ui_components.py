"""Reusable Executive Fintech UI Components & Financial Formatters.

Provides modular CSS loading, crisp inline Lucide SVG icons, compact + exact
PKR currency formatting (preventing KPI card ellipsis truncation), KPI grids,
section headers, and the monospace Linear Regression equation callout banner.
"""

from __future__ import annotations

import base64
import html
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence
import streamlit as st

STYLESHEET_PATH = Path(__file__).resolve().parent / "styles.css"

# Minimal, crisp 16px/18px Lucide-style stroke SVG icons (no generic emojis)
ICONS: dict[str, str] = {
    "logo": (
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#F2F2F2" '
        'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline>'
        '<polyline points="16 7 22 7 22 13"></polyline></svg>'
    ),
    "database": (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<ellipse cx="12" cy="5" rx="9" ry="3"></ellipse>'
        '<path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"></path>'
        '<path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path></svg>'
    ),
    "sliders": (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="4" y1="21" x2="4" y2="14"></line><line x1="4" y1="10" x2="4" y2="3"></line>'
        '<line x1="12" y1="21" x2="12" y2="12"></line><line x1="12" y1="8" x2="12" y2="3"></line>'
        '<line x1="20" y1="21" x2="20" y2="16"></line><line x1="20" y1="12" x2="20" y2="3"></line>'
        '<line x1="1" y1="14" x2="7" y2="14"></line><line x1="9" y1="8" x2="15" y2="8"></line>'
        '<line x1="17" y1="16" x2="23" y2="16"></line></svg>'
    ),
    "cpu": (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="4" y="4" width="16" height="16" rx="2" ry="2"></rect>'
        '<rect x="9" y="9" width="6" height="6"></rect>'
        '<line x1="9" y1="1" x2="9" y2="4"></line><line x1="15" y1="1" x2="15" y2="4"></line>'
        '<line x1="9" y1="20" x2="9" y2="23"></line><line x1="15" y1="20" x2="15" y2="23"></line>'
        '<line x1="20" y1="9" x2="23" y2="9"></line><line x1="20" y1="14" x2="23" y2="14"></line>'
        '<line x1="1" y1="9" x2="4" y2="9"></line><line x1="1" y1="14" x2="4" y2="14"></line></svg>'
    ),
    "plus": (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg>'
    ),
    "income": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="12" y1="19" x2="12" y2="5"></line>'
        '<polyline points="5 12 12 5 19 12"></polyline></svg>'
    ),
    "expense": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="12" y1="5" x2="12" y2="19"></line>'
        '<polyline points="19 12 12 19 5 12"></polyline></svg>'
    ),
    "wallet": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 12V7H5a2 2 0 0 1 0-4h14v4"></path>'
        '<path d="M3 5v14a2 2 0 0 0 2 2h16v-5"></path>'
        '<path d="M18 12a2 2 0 0 0 0 4h4v-4Z"></path></svg>'
    ),
    "layers": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="12 2 2 7 12 12 22 7 12 2"></polygon>'
        '<polyline points="2 17 12 22 22 17"></polyline>'
        '<polyline points="2 12 12 17 22 12"></polyline></svg>'
    ),
    "forecast": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"></polyline>'
        '<polyline points="17 6 23 6 23 12"></polyline></svg>'
    ),
    "target": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"></circle>'
        '<circle cx="12" cy="12" r="6"></circle>'
        '<circle cx="12" cy="12" r="2"></circle></svg>'
    ),
    "check": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="20 6 9 17 4 12"></polyline></svg>'
    ),
    "download": (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>'
        '<polyline points="7 10 12 15 17 10"></polyline>'
        '<line x1="12" y1="15" x2="12" y2="3"></line></svg>'
    ),
}


@dataclass(frozen=True)
class KPICardSpec:
    """Specification for an executive KPI card."""

    label: str
    value: str
    sub_value: str = ""
    badge_text: str = ""
    badge_tone: str = "neutral"  # "pos" | "neg" | "neutral" | "accent"
    icon_name: str = "wallet"
    accent: bool = False
    is_text_value: bool = False
    tooltip: str = ""


def inject_design_system() -> None:
    """Inject the ExpenseWise executive stylesheet into the active Streamlit page."""
    css_text = STYLESHEET_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css_text}</style>", unsafe_allow_html=True)


def format_pkr_exact(amount: float) -> str:
    """Format exact PKR currency figure (e.g. 'Rs. 1,605,450')."""
    sign = "-" if amount < 0 else ""
    return f"{sign}Rs. {abs(amount):,.0f}"


def format_pkr_compact(amount: float) -> tuple[str, str]:
    """Return (headline_figure, exact_sub_label) so large figures never truncate.

    Numbers >= 1,000,000 render compactly as `Rs. 1.61M` with `Rs. 1,605,450`
    shown cleanly underneath; smaller figures render in full (`Rs. 58,420`).
    """
    exact = format_pkr_exact(amount)
    abs_val = abs(amount)
    sign = "-" if amount < 0 else ""
    if abs_val >= 1_000_000_000:
        return f"{sign}Rs. {abs_val / 1_000_000_000:.2f}B", f"Exact: {exact}"
    if abs_val >= 1_000_000:
        return f"{sign}Rs. {abs_val / 1_000_000:.2f}M", f"Exact: {exact}"
    return exact, ""


def render_sidebar_brand() -> None:
    """Render the Midnight Navy sidebar brand lockup."""
    st.markdown(
        f"""
        <div class="sb-brand">
            <div class="sb-brand-mark">{ICONS["logo"]}</div>
            <div>
                <div class="sb-brand-name">ExpenseWise</div>
                <div class="sb-brand-tag">Financial &amp; ML Intelligence</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_section(title: str, icon_name: str) -> None:
    """Render a crisp uppercase section header inside the Midnight Navy sidebar."""
    icon_svg = ICONS.get(icon_name, "")
    safe_title = html.escape(title)
    st.markdown(
        f'<div class="sb-section-label">{icon_svg}<span>{safe_title}</span></div>',
        unsafe_allow_html=True,
    )


def render_executive_header(
    start_month: str,
    end_month: str,
    records_count: int,
    months_count: int,
    dataset_label: str,
    report_csv_bytes: bytes | None = None,
) -> None:
    """Render the top executive brand bar with live active window, status badge & Export Report CTA."""
    safe_start = html.escape(start_month)
    safe_end = html.escape(end_month)
    safe_ds = html.escape(dataset_label)
    export_html = ""
    if report_csv_bytes:
        b64 = base64.b64encode(report_csv_bytes).decode("ascii")
        export_html = (
            f'<a class="export-report-btn" download="expensewise_monthly_report.csv" '
            f'href="data:text/csv;base64,{b64}">'
            f'{ICONS["download"]}<span>Export Report</span></a>'
        )
    st.markdown(
        f"""
        <div class="exec-header-card">
            <div class="exec-header-left">
                <div class="exec-logo-box">{ICONS["logo"]}</div>
                <div>
                    <div class="exec-title-row">
                        <h1 class="exec-title">ExpenseWise</h1>
                        <span class="exec-env-pill">Executive Analytics &middot; ML Forecast</span>
                    </div>
                    <p class="exec-subtitle">
                        <span>Period:</span>
                        <span class="mono-chip">{safe_start} &ndash; {safe_end}</span>
                        <span>&middot;</span>
                        <span class="mono-chip">{months_count:,} Active Months</span>
                        <span>&middot;</span>
                        <span class="mono-chip">{records_count:,} Verified Records</span>
                    </p>
                </div>
            </div>
            <div class="exec-header-right">
                <span class="status-badge"><span class="status-dot"></span>{safe_ds}</span>
                {export_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_grid(cards: Sequence[KPICardSpec], columns: int = 5, compact: bool = False) -> None:
    """Render a responsive, equal-height grid of executive KPI cards."""
    grid_cls = {4: "kpi-grid-4", 5: "kpi-grid-5", 6: "kpi-grid-6"}.get(columns, "kpi-grid-4")
    card_html_parts: list[str] = []

    for card in cards:
        classes = ["kpi-card"]
        if card.accent:
            classes.append("kpi-accent")
        if compact:
            classes.append("kpi-compact")
        val_cls = "kpi-value kpi-text-val" if card.is_text_value else "kpi-value"
        tone = card.badge_tone if card.badge_tone in {"pos", "neg", "neutral", "accent"} else "neutral"
        icon_svg = ICONS.get(card.icon_name, ICONS["wallet"])
        tooltip_attr = f' title="{html.escape(card.tooltip)}"' if card.tooltip else ""

        sub_html = (
            f'<div class="kpi-exact">{html.escape(card.sub_value)}</div>'
            if card.sub_value
            else ('<div class="kpi-exact">&nbsp;</div>' if not compact else "")
        )
        badge_html = (
            f'<div class="kpi-footer"><span class="kpi-pill {tone}">{html.escape(card.badge_text)}</span></div>'
            if card.badge_text
            else ""
        )

        card_html_parts.append(
            f'<div class="{" ".join(classes)}"{tooltip_attr}>'
            f'<div>'
            f'<div class="kpi-top">'
            f'<span class="kpi-label">{html.escape(card.label)}</span>'
            f'<span class="kpi-icon">{icon_svg}</span>'
            f'</div>'
            f'<div class="{val_cls}">{html.escape(card.value)}</div>'
            f'{sub_html}'
            f'</div>'
            f'{badge_html}'
            f'</div>'
        )

    st.markdown(
        f'<div class="{grid_cls}">{"".join(card_html_parts)}</div>',
        unsafe_allow_html=True,
    )


def render_section_header(title: str, meta: str = "") -> None:
    """Render a clean card title & optional monospace metadata subtitle."""
    meta_html = f'<span class="section-card-meta">{html.escape(meta)}</span>' if meta else ""
    st.markdown(
        f'<div class="section-card-header">'
        f'<h3 class="section-card-title">{html.escape(title)}</h3>'
        f'{meta_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_equation_banner(intercept: float, slope: float, train_months: int, test_months: int) -> None:
    """Render the styled monospace Linear Regression formula callout banner."""
    op = "+" if slope >= 0 else "-"
    split_note = (
        f"Chronological Split: {train_months} Train / {test_months} Holdout Test Months · Metric: MAE"
        if test_months > 0
        else f"Trained on {train_months} Historical Months · Metric: MAE"
    )
    st.markdown(
        f"""
        <div class="equation-banner">
            <div class="equation-left">
                <span class="equation-tag">Fitted Regression Model</span>
                <span class="equation-formula">
                    Estimated_Expenditure(t) = {intercept:,.2f}
                    <span class="accent-op">{op}</span>
                    {abs(slope):,.2f} &times; Month_Index(t)
                </span>
            </div>
            <div class="equation-meta">{html.escape(split_note)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
