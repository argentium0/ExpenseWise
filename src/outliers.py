"""Outlier Detection & Handling.

Flags unusually large or small transactions using the Interquartile Range (IQR)
rule, computed separately for every (transaction type, category) group so that
a normal rent payment is never compared against a cup of coffee.

For each group with enough transactions:

    Q1, Q3      = 25th and 75th percentile of the group's amounts
    IQR         = max(Q3 - Q1, SPREAD_FLOOR * median)
    lower_fence = max(0, Q1 - k * IQR)
    upper_fence = Q3 + k * IQR

A transaction is an outlier when its amount falls outside the fences. The
multiplier ``k`` defaults to 3.0 (Tukey's "far out" fence), which suits
right-skewed spending data; 1.5 is available as a stricter setting.

Handling methods:
    remove : drop flagged transactions before monthly totals are calculated
    cap    : keep every row but clip flagged amounts to the nearest fence
    off    : detect and report only; data is left unchanged
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.chart_theme import (
    AXIS_LINE,
    GRID_HAIRLINE,
    MIDNIGHT_NAVY,
    SAFETY_ORANGE,
    SLATE_MUTED,
    apply_executive_layout,
)

VALID_METHODS = ("remove", "cap", "off")
DEFAULT_METHOD = "remove"
DEFAULT_MULTIPLIER = 3.0
DEFAULT_MIN_GROUP_SIZE = 8
# Minimum spread (as a share of the median) so fixed-price categories such as
# rent, where most payments are identical (IQR = 0), don't flag a small price change.
SPREAD_FLOOR = 0.10

GROUP_KEYS = ["transaction_type", "category"]


@dataclass(frozen=True)
class OutlierReport:
    """Audit summary of the outlier detection and handling step."""

    method: str
    multiplier: float
    rows_checked: int
    groups_evaluated: int
    groups_skipped: int
    outliers_detected: int
    high_outliers: int
    low_outliers: int
    rows_removed: int
    values_capped: int
    amount_before: float
    amount_after: float

    @property
    def outlier_share_pct(self) -> float:
        return (self.outliers_detected / self.rows_checked * 100.0) if self.rows_checked else 0.0

    @property
    def amount_adjusted(self) -> float:
        return self.amount_before - self.amount_after


def _validate(method: str, multiplier: float, min_group_size: int) -> None:
    if method not in VALID_METHODS:
        raise ValueError(f"method must be one of {VALID_METHODS}, got {method!r}")
    if multiplier <= 0:
        raise ValueError("multiplier must be positive")
    if min_group_size < 4:
        raise ValueError("min_group_size must be at least 4 to estimate quartiles")


def compute_group_fences(
    clean_df: pd.DataFrame,
    multiplier: float = DEFAULT_MULTIPLIER,
    min_group_size: int = DEFAULT_MIN_GROUP_SIZE,
) -> pd.DataFrame:
    """Compute IQR fences for every (transaction type, category) group with enough rows."""
    columns = [*GROUP_KEYS, "count", "q1", "median", "q3", "iqr", "lower_fence", "upper_fence"]
    if clean_df.empty:
        return pd.DataFrame(columns=columns)

    rows: list[dict[str, object]] = []
    for (tx_type, category), grp in clean_df.groupby(GROUP_KEYS, sort=True):
        if len(grp) < min_group_size:
            continue
        amounts = grp["amount"].astype(float)
        q1 = float(amounts.quantile(0.25))
        median = float(amounts.quantile(0.50))
        q3 = float(amounts.quantile(0.75))
        iqr = max(q3 - q1, SPREAD_FLOOR * abs(median))
        rows.append(
            {
                "transaction_type": tx_type,
                "category": category,
                "count": int(len(grp)),
                "q1": q1,
                "median": median,
                "q3": q3,
                "iqr": iqr,
                "lower_fence": max(0.0, q1 - multiplier * iqr),
                "upper_fence": q3 + multiplier * iqr,
            }
        )
    return pd.DataFrame(rows, columns=columns)


def detect_outliers(
    clean_df: pd.DataFrame,
    multiplier: float = DEFAULT_MULTIPLIER,
    min_group_size: int = DEFAULT_MIN_GROUP_SIZE,
) -> pd.DataFrame:
    """Return a copy of ``clean_df`` with fences and an ``is_outlier`` flag per row."""
    _validate(DEFAULT_METHOD, multiplier, min_group_size)
    base = clean_df.reset_index(drop=True).copy()
    fences = compute_group_fences(base, multiplier, min_group_size)

    flagged = base.merge(
        fences[[*GROUP_KEYS, "lower_fence", "upper_fence"]],
        how="left",
        on=GROUP_KEYS,
    )
    has_fence = flagged["upper_fence"].notna()
    too_high = has_fence & (flagged["amount"] > flagged["upper_fence"])
    too_low = has_fence & (flagged["amount"] < flagged["lower_fence"])
    flagged["is_outlier"] = too_high | too_low
    flagged["outlier_direction"] = np.select([too_high, too_low], ["high", "low"], default="")
    return flagged


def handle_outliers(
    clean_df: pd.DataFrame,
    method: str = DEFAULT_METHOD,
    multiplier: float = DEFAULT_MULTIPLIER,
    min_group_size: int = DEFAULT_MIN_GROUP_SIZE,
) -> tuple[pd.DataFrame, OutlierReport, pd.DataFrame]:
    """Detect outliers and apply the chosen handling method.

    Returns ``(handled_df, report, outlier_rows)`` where ``handled_df`` keeps the
    same columns as the input, and ``outlier_rows`` lists every flagged
    transaction with its fences (useful for review and display).
    """
    _validate(method, multiplier, min_group_size)
    original_columns = list(clean_df.columns)
    flagged = detect_outliers(clean_df, multiplier, min_group_size)
    fences = compute_group_fences(clean_df, multiplier, min_group_size)

    outlier_mask = flagged["is_outlier"]
    outlier_rows = flagged.loc[outlier_mask].copy()

    if method == "remove":
        handled = flagged.loc[~outlier_mask].copy()
        rows_removed, values_capped = int(outlier_mask.sum()), 0
    elif method == "cap":
        handled = flagged.copy()
        has_fence = handled["upper_fence"].notna()
        handled.loc[has_fence, "amount"] = handled.loc[has_fence, "amount"].clip(
            lower=handled.loc[has_fence, "lower_fence"],
            upper=handled.loc[has_fence, "upper_fence"],
        )
        rows_removed, values_capped = 0, int(outlier_mask.sum())
    else:  # "off"
        handled = flagged.copy()
        rows_removed, values_capped = 0, 0

    handled = handled[original_columns].reset_index(drop=True)
    n_groups_total = int(clean_df.groupby(GROUP_KEYS).ngroups) if not clean_df.empty else 0

    report = OutlierReport(
        method=method,
        multiplier=float(multiplier),
        rows_checked=int(len(clean_df)),
        groups_evaluated=int(len(fences)),
        groups_skipped=n_groups_total - int(len(fences)),
        outliers_detected=int(outlier_mask.sum()),
        high_outliers=int((flagged["outlier_direction"] == "high").sum()),
        low_outliers=int((flagged["outlier_direction"] == "low").sum()),
        rows_removed=rows_removed,
        values_capped=values_capped,
        amount_before=float(clean_df["amount"].sum()) if not clean_df.empty else 0.0,
        amount_after=float(handled["amount"].sum()) if not handled.empty else 0.0,
    )
    return handled, report, outlier_rows


def plot_outlier_overview(
    clean_df: pd.DataFrame,
    multiplier: float = DEFAULT_MULTIPLIER,
    min_group_size: int = DEFAULT_MIN_GROUP_SIZE,
    max_categories: int = 8,
) -> go.Figure:
    """Strip chart of expense amounts per category on a log scale.

    Normal transactions are Midnight Navy, outliers Safety Orange, and each
    category's upper fence is drawn as a slate tick.
    """
    flagged = detect_outliers(clean_df, multiplier, min_group_size)
    expenses = flagged.loc[flagged["transaction_type"] == "Expense"]
    fig = go.Figure()
    if expenses.empty:
        fig.add_annotation(text="No expense records available", x=0.5, y=0.5,
                           xref="paper", yref="paper", showarrow=False)
        return apply_executive_layout(fig, height=360, show_legend=False)

    top = (
        expenses.groupby("category")["amount"].sum().sort_values(ascending=False)
        .head(max_categories).index.tolist()
    )
    view = expenses.loc[expenses["category"].isin(top)]
    normal = view.loc[~view["is_outlier"]]
    outl = view.loc[view["is_outlier"]]
    fence_rows = view.dropna(subset=["upper_fence"]).drop_duplicates("category")

    fig.add_trace(go.Scatter(
        x=normal["amount"], y=normal["category"], mode="markers", name="Normal transaction",
        marker={"size": 6, "color": MIDNIGHT_NAVY, "opacity": 0.35},
        hovertemplate="%{y}: <b>%{x:,.2f}</b><extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=outl["amount"], y=outl["category"], mode="markers", name="Outlier",
        marker={"size": 10, "color": SAFETY_ORANGE, "line": {"width": 1.5, "color": "#FFFFFF"}},
        hovertemplate="%{y}: <b>%{x:,.2f}</b> (outlier)<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=fence_rows["upper_fence"], y=fence_rows["category"], mode="markers", name="Upper fence",
        marker={"size": 18, "color": SLATE_MUTED, "symbol": "line-ns-open", "line": {"width": 2.5}},
        hovertemplate="%{y} fence: <b>%{x:,.2f}</b><extra></extra>",
    ))

    apply_executive_layout(fig, height=380, y_prefix="", hovermode="closest")
    fig.update_layout(
        xaxis={"type": "log", "showgrid": True, "gridcolor": GRID_HAIRLINE, "title": "Amount (log scale)",
               "tickformat": ",.0f", "automargin": True},
        yaxis={"showgrid": False, "showline": True, "linecolor": AXIS_LINE, "tickprefix": "",
               "tickformat": "", "automargin": True, "categoryorder": "array",
               "categoryarray": list(reversed(top))},
    )
    return fig
