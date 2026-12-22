"""Modules 4 & 5: Income & Expense Analysis, Spending Pattern Analysis & Plotly Visuals.

Computes financial KPIs, monthly & category breakdowns, and renders interactive
executive Plotly Bar Charts, Donut/Pie Charts, and Line Charts.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.chart_theme import (
    AXIS_LINE,
    EXECUTIVE_SERIES_PALETTE,
    GRID_HAIRLINE,
    MIDNIGHT_NAVY,
    SAFETY_ORANGE,
    SLATE_MUTED,
    apply_executive_layout,
)


@dataclass(frozen=True)
class FinancialSummary:
    """High-level KPI metrics across the analyzed period."""

    total_income: float
    total_expense: float
    remaining_balance: float
    savings_rate_pct: float
    avg_monthly_income: float
    avg_monthly_expense: float
    avg_monthly_balance: float
    highest_spending_category: str
    highest_category_amount: float
    highest_category_share_pct: float
    highest_spending_month: str
    highest_month_expense: float
    months_count: int
    transactions_count: int


def compute_category_summary(clean_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate expenditure totals, counts, averages, and percentage shares by category."""
    expenses = clean_df.loc[clean_df["transaction_type"] == "Expense"]
    if expenses.empty:
        return pd.DataFrame(
            columns=["category", "total_amount", "transaction_count", "average_amount", "share_pct"]
        )

    summary = (
        expenses.groupby("category", as_index=False)
        .agg(
            total_amount=("amount", "sum"),
            transaction_count=("amount", "count"),
            average_amount=("amount", "mean"),
        )
        .sort_values("total_amount", ascending=False)
        .reset_index(drop=True)
    )
    grand_total = summary["total_amount"].sum()
    summary["share_pct"] = np.where(grand_total > 0, (summary["total_amount"] / grand_total) * 100.0, 0.0)
    return summary


def compute_payment_summary(clean_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate expenditure totals and shares by payment method."""
    expenses = clean_df.loc[clean_df["transaction_type"] == "Expense"]
    if expenses.empty:
        return pd.DataFrame(columns=["payment_method", "total_amount", "transaction_count", "share_pct"])

    summary = (
        expenses.groupby("payment_method", as_index=False)
        .agg(total_amount=("amount", "sum"), transaction_count=("amount", "count"))
        .sort_values("total_amount", ascending=False)
        .reset_index(drop=True)
    )
    total = summary["total_amount"].sum()
    summary["share_pct"] = np.where(total > 0, (summary["total_amount"] / total) * 100.0, 0.0)
    return summary


def compute_financial_summary(
    clean_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    category_df: pd.DataFrame,
) -> FinancialSummary:
    """Compute overall KPIs for income, expenditure, savings, and peak spending."""
    total_income = float(monthly_df["total_income"].sum()) if not monthly_df.empty else 0.0
    total_expense = float(monthly_df["total_expense"].sum()) if not monthly_df.empty else 0.0
    remaining_balance = total_income - total_expense
    savings_rate = (remaining_balance / total_income * 100.0) if total_income > 0 else 0.0

    avg_inc = float(monthly_df["total_income"].mean()) if not monthly_df.empty else 0.0
    avg_exp = float(monthly_df["total_expense"].mean()) if not monthly_df.empty else 0.0
    avg_bal = float(monthly_df["remaining_balance"].mean()) if not monthly_df.empty else 0.0

    if not category_df.empty:
        top_cat_row = category_df.iloc[0]
        top_cat = str(top_cat_row["category"])
        top_cat_amt = float(top_cat_row["total_amount"])
        top_cat_share = float(top_cat_row["share_pct"])
    else:
        top_cat, top_cat_amt, top_cat_share = "N/A", 0.0, 0.0

    if not monthly_df.empty:
        peak_idx = monthly_df["total_expense"].idxmax()
        peak_month = str(monthly_df.loc[peak_idx, "year_month"])
        peak_amt = float(monthly_df.loc[peak_idx, "total_expense"])
    else:
        peak_month, peak_amt = "N/A", 0.0

    return FinancialSummary(
        total_income=total_income,
        total_expense=total_expense,
        remaining_balance=remaining_balance,
        savings_rate_pct=savings_rate,
        avg_monthly_income=avg_inc,
        avg_monthly_expense=avg_exp,
        avg_monthly_balance=avg_bal,
        highest_spending_category=top_cat,
        highest_category_amount=top_cat_amt,
        highest_category_share_pct=top_cat_share,
        highest_spending_month=peak_month,
        highest_month_expense=peak_amt,
        months_count=len(monthly_df),
        transactions_count=len(clean_df),
    )


def _empty_figure(message: str, height: int = 360) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font={"size": 13, "color": SLATE_MUTED},
    )
    return apply_executive_layout(fig, height=height, show_legend=False)


def plot_income_vs_expense_bar(monthly_df: pd.DataFrame) -> go.Figure:
    """Interactive Grouped Bar Chart: Monthly Income vs. Monthly Expenditure."""
    if monthly_df.empty:
        return _empty_figure("No monthly records available")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=monthly_df["year_month"],
            y=monthly_df["total_income"],
            name="Monthly Income",
            marker={"color": MIDNIGHT_NAVY, "cornerradius": 4},
            hovertemplate="Income: <b>Rs. %{y:,.0f}</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=monthly_df["year_month"],
            y=monthly_df["total_expense"],
            name="Monthly Expenditure",
            marker={"color": SAFETY_ORANGE, "cornerradius": 4},
            hovertemplate="Expenditure: <b>Rs. %{y:,.0f}</b><extra></extra>",
        )
    )

    y_max = float(max(monthly_df["total_income"].max(), monthly_df["total_expense"].max()))
    fig.update_layout(barmode="group", bargap=0.24, bargroupgap=0.08)
    return apply_executive_layout(fig, height=370, y_max=y_max)


def plot_monthly_spending_line(monthly_df: pd.DataFrame) -> go.Figure:
    """Interactive Line Chart: Monthly Income, Expenditure & Remaining Balance Trends."""
    if monthly_df.empty:
        return _empty_figure("No monthly trend data available")

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=monthly_df["year_month"],
            y=monthly_df["total_income"],
            mode="lines+markers",
            name="Monthly Income",
            line={"color": MIDNIGHT_NAVY, "width": 2.5},
            marker={"size": 6, "color": MIDNIGHT_NAVY, "line": {"width": 1.5, "color": "#FFFFFF"}},
            hovertemplate="Income: <b>Rs. %{y:,.0f}</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["year_month"],
            y=monthly_df["total_expense"],
            mode="lines+markers",
            name="Monthly Expenditure",
            line={"color": SAFETY_ORANGE, "width": 2.6},
            marker={"size": 6, "color": SAFETY_ORANGE, "line": {"width": 1.5, "color": "#FFFFFF"}},
            hovertemplate="Expenditure: <b>Rs. %{y:,.0f}</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["year_month"],
            y=monthly_df["remaining_balance"],
            mode="lines+markers",
            name="Remaining Balance",
            line={"color": SLATE_MUTED, "width": 2.0, "dash": "dash"},
            marker={"size": 5, "color": SLATE_MUTED},
            fill="tozeroy",
            fillcolor="rgba(2, 9, 48, 0.04)",
            hovertemplate="Balance: <b>Rs. %{y:,.0f}</b><extra></extra>",
        )
    )

    y_max = float(
        max(
            monthly_df["total_income"].max(),
            monthly_df["total_expense"].max(),
            monthly_df["remaining_balance"].max(),
        )
    )
    y_min = float(min(0.0, monthly_df["remaining_balance"].min()))
    return apply_executive_layout(fig, height=370, y_max=y_max, y_min=y_min)


def plot_category_bar(category_df: pd.DataFrame) -> go.Figure:
    """Interactive Horizontal Bar Chart: Ranked Expenditure by Category."""
    if category_df.empty:
        return _empty_figure("No expense records available")

    ordered = category_df.sort_values("total_amount", ascending=True).reset_index(drop=True)
    n = len(ordered)
    # Highlight #1 highest spending category in Safety Orange; others in Midnight Navy / Slate
    bar_colors = [
        SAFETY_ORANGE if idx == n - 1 else MIDNIGHT_NAVY if idx >= max(0, n - 3) else "#2B3566"
        for idx in range(n)
    ]

    fig = go.Figure(
        go.Bar(
            x=ordered["total_amount"],
            y=ordered["category"],
            orientation="h",
            marker={"color": bar_colors, "cornerradius": 5},
            text=[f"Rs. {amt:,.0f}" for amt in ordered["total_amount"]],
            textposition="outside",
            textfont={"family": "JetBrains Mono, monospace", "size": 11, "color": MIDNIGHT_NAVY},
            customdata=np.stack([ordered["share_pct"], ordered["transaction_count"]], axis=-1),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Total Spent: <b>Rs. %{x:,.0f}</b><br>"
                "Share: <b>%{customdata[0]:.1f}%</b> (%{customdata[1]:.0f} txns)"
                "<extra></extra>"
            ),
        )
    )

    max_x = float(ordered["total_amount"].max())
    apply_executive_layout(fig, height=365, y_prefix="", show_legend=False, hovermode="closest")
    fig.update_layout(
        margin={"l": 92, "r": 32, "t": 20, "b": 52},
        xaxis={
            "automargin": True,
            "range": [0, max_x * 1.30],
            "gridcolor": GRID_HAIRLINE,
            "showgrid": True,
            "showline": False,
            "zeroline": False,
            "tickprefix": "Rs. ",
            "tickformat": ",.0f",
            "tickangle": 0,
            "tickfont": {"family": "JetBrains Mono, monospace", "size": 10.5, "color": SLATE_MUTED},
        },
        yaxis={
            "automargin": True,
            "tickprefix": "",
            "tickformat": "",
            "showgrid": False,
            "showline": True,
            "linecolor": AXIS_LINE,
            "tickfont": {"family": "Plus Jakarta Sans, sans-serif", "size": 12, "color": MIDNIGHT_NAVY},
        },
    )
    return fig


def plot_category_pie(category_df: pd.DataFrame) -> go.Figure:
    """Interactive Executive Donut Chart: Category Expense Share."""
    if category_df.empty:
        return _empty_figure("No expense records available")

    total_spent = float(category_df["total_amount"].sum())
    if total_spent >= 1_000_000:
        center_val = f"Rs. {total_spent / 1_000_000:.2f}M"
    else:
        center_val = f"Rs. {total_spent:,.0f}"

    colors = [
        SAFETY_ORANGE if i == 0 else EXECUTIVE_SERIES_PALETTE[(i - 1) % len(EXECUTIVE_SERIES_PALETTE)]
        for i in range(len(category_df))
    ]
    # Ensure slice 0 is Safety Orange and slice 1 is Midnight Navy without collision
    if len(category_df) >= 2:
        colors = [SAFETY_ORANGE, MIDNIGHT_NAVY, "#232E66", "#5A627A", "#8E96AB", "#BFC4D2", "#FF8559"][
            : len(category_df)
        ]

    fig = go.Figure(
        go.Pie(
            labels=category_df["category"],
            values=category_df["total_amount"],
            hole=0.62,
            sort=False,
            direction="clockwise",
            marker={"colors": colors, "line": {"color": "#FFFFFF", "width": 2.5}},
            textinfo="percent",
            textposition="inside",
            insidetextorientation="horizontal",
            textfont={"family": "JetBrains Mono, monospace", "size": 11, "color": "#FFFFFF"},
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Amount: <b>Rs. %{value:,.0f}</b><br>"
                "Share: <b>%{percent}</b><extra></extra>"
            ),
        )
    )

    fig.update_layout(
        height=365,
        margin={"l": 12, "r": 12, "t": 44, "b": 16},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=True,
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.04,
            "xanchor": "center",
            "x": 0.5,
            "font": {"family": "Plus Jakarta Sans, sans-serif", "size": 11.5, "color": MIDNIGHT_NAVY},
        },
        hoverlabel={
            "bgcolor": MIDNIGHT_NAVY,
            "bordercolor": MIDNIGHT_NAVY,
            "font": {"family": "JetBrains Mono, monospace", "size": 12, "color": "#FFFFFF"},
        },
        annotations=[
            {
                "text": (
                    f"<span style='font-size:11px;color:{SLATE_MUTED};font-family:Plus Jakarta Sans'>TOTAL SPENT</span>"
                    f"<br><b style='font-size:15px;color:{MIDNIGHT_NAVY};font-family:JetBrains Mono'>{center_val}</b>"
                ),
                "x": 0.5,
                "y": 0.5,
                "font": {"size": 13},
                "showarrow": False,
            }
        ],
    )
    return fig


def plot_category_trends_line(clean_df: pd.DataFrame, top_n: int = 5) -> go.Figure:
    """Interactive Multi-Series Line Chart: Top Expense Categories Over Time."""
    expenses = clean_df.loc[clean_df["transaction_type"] == "Expense"]
    if expenses.empty:
        return _empty_figure("No category trend data available")

    top_cats = (
        expenses.groupby("category")["amount"]
        .sum()
        .sort_values(ascending=False)
        .head(top_n)
        .index.tolist()
    )

    pivot = (
        expenses.loc[expenses["category"].isin(top_cats)]
        .groupby(["year_month", "category"])["amount"]
        .sum()
        .unstack(fill_value=0.0)
        .sort_index()
    )

    series_colors = [SAFETY_ORANGE, MIDNIGHT_NAVY, "#232E66", SLATE_MUTED, "#8E96AB"]
    fig = go.Figure()
    for idx, cat in enumerate(top_cats):
        if cat in pivot.columns:
            color = series_colors[idx % len(series_colors)]
            fig.add_trace(
                go.Scatter(
                    x=pivot.index,
                    y=pivot[cat],
                    mode="lines+markers",
                    name=cat,
                    line={"color": color, "width": 2.4 if idx < 2 else 1.9},
                    marker={"size": 5.5, "color": color, "line": {"width": 1, "color": "#FFFFFF"}},
                    hovertemplate=f"{cat}: <b>Rs. %{{y:,.0f}}</b><extra></extra>",
                )
            )

    y_max = float(pivot.to_numpy().max()) if not pivot.empty else 1000.0
    return apply_executive_layout(fig, height=360, y_max=y_max)
