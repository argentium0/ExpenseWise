"""Shared Executive Fintech Plotly Theme & Layout Helpers.

Enforces strict Midnight Navy (#020930), Moon White (#F2F2F2), and Safety Orange
(#FF5A1F) visual tokens, non-overlapping top horizontal legends (y=1.12), top
y-axis headroom, minimal gridlines, and rich PKR hover tooltips.
"""

from __future__ import annotations

import plotly.graph_objects as go

MIDNIGHT_NAVY = "#020930"
MOON_WHITE = "#F2F2F2"
SAFETY_ORANGE = "#FF5A1F"
SLATE_MUTED = "#5A627A"
GRID_HAIRLINE = "rgba(2, 9, 48, 0.06)"
AXIS_LINE = "rgba(2, 9, 48, 0.10)"
MAE_BAND_FILL = "rgba(255, 90, 31, 0.14)"
ORANGE_HALO = "rgba(255, 90, 31, 0.24)"

# Harmonious categorical series derived strictly from Midnight Navy, Slate & Safety Orange
EXECUTIVE_SERIES_PALETTE = [
    "#020930",  # Midnight Navy
    "#FF5A1F",  # Safety Orange
    "#232E66",  # Deep Indigo Navy
    "#5A627A",  # Muted Cool Slate
    "#FF8559",  # Softened Safety Orange
    "#8E96AB",  # Silver Slate
    "#BFC4D2",  # Mist Slate
]

PLOTLY_CONFIG: dict[str, object] = {
    "displayModeBar": False,
    "responsive": True,
}


def apply_executive_layout(
    fig: go.Figure,
    height: int = 370,
    y_max: float | None = None,
    y_min: float = 0.0,
    y_prefix: str = "Rs. ",
    show_legend: bool = True,
    hovermode: str = "x unified",
) -> go.Figure:
    """Apply consistent Bloomberg/Stripe-grade layout styling to a Plotly figure."""
    yaxis_cfg: dict[str, object] = {
        "automargin": True,
        "gridcolor": GRID_HAIRLINE,
        "gridwidth": 1,
        "zeroline": False,
        "showline": False,
        "tickprefix": y_prefix,
        "tickformat": ",.0f",
        "tickfont": {
            "family": "JetBrains Mono, monospace",
            "size": 11,
            "color": SLATE_MUTED,
        },
    }
    if y_max is not None and y_max > y_min:
        # 16% top headroom prevents data peaks from ever colliding with top legend/annotations
        span = y_max - y_min
        lower = y_min * 1.12 if y_min < 0 else 0.0
        yaxis_cfg["range"] = [lower, y_max + span * 0.16]

    fig.update_layout(
        height=height,
        margin={"l": 78, "r": 24, "t": 58 if show_legend else 24, "b": 54},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={
            "family": "Plus Jakarta Sans, Inter, sans-serif",
            "color": MIDNIGHT_NAVY,
            "size": 12,
        },
        showlegend=show_legend,
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.12,
            "xanchor": "left",
            "x": 0.0,
            "bgcolor": "rgba(0,0,0,0)",
            "font": {
                "family": "Plus Jakarta Sans, Inter, sans-serif",
                "size": 11.5,
                "color": MIDNIGHT_NAVY,
            },
            "itemsizing": "constant",
        },
        hovermode=hovermode,
        hoverlabel={
            "bgcolor": MIDNIGHT_NAVY,
            "bordercolor": MIDNIGHT_NAVY,
            "font": {
                "family": "JetBrains Mono, monospace",
                "size": 12,
                "color": "#FFFFFF",
            },
        },
        xaxis={
            "automargin": True,
            "showgrid": False,
            "showline": True,
            "linecolor": AXIS_LINE,
            "linewidth": 1,
            "tickfont": {
                "family": "JetBrains Mono, monospace",
                "size": 10.5,
                "color": SLATE_MUTED,
            },
            "tickangle": -30,
        },
        yaxis=yaxis_cfg,
    )
    return fig
