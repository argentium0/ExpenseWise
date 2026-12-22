"""Unit tests verifying ExpenseWise data cleaning, forecasting, 3D logo, and upload-first UI."""

from __future__ import annotations

import io
import pandas as pd
import plotly.graph_objects as go
import pytest

from scripts.generate_dataset import generate_raw_dataset
from src.analysis import (
    compute_category_summary,
    compute_financial_summary,
    compute_payment_summary,
    plot_category_bar,
    plot_category_pie,
    plot_category_trends_line,
    plot_income_vs_expense_bar,
    plot_monthly_spending_line,
)
from src.categorization import standardize_category, standardize_payment_method
from src.chart_theme import MIDNIGHT_NAVY, SAFETY_ORANGE
from src.data_loader import load_finance_csv, normalize_schema
from src.frontend.builder import LOGO_PATH, build_expensewise_html, load_logo_svg
from src.prediction import plot_expenditure_forecast, train_and_predict_expenditure
from src.preprocessing import calculate_monthly_totals, preprocess_transactions
from src.ui_components import format_pkr_compact, format_pkr_exact


def test_standalone_3d_logo_svg_is_pure_symbol() -> None:
    assert LOGO_PATH.exists()
    svg = load_logo_svg()
    assert svg.startswith("<svg") and svg.endswith("</svg>")
    assert "<polygon" in svg
    # Must be a pure 3D symbol with no text tags
    assert "<text" not in svg.lower()
    assert "#020930" in svg
    assert "#FF5A1F" in svg


def test_upload_first_multipage_app_and_three_team_members() -> None:
    html_bundle = build_expensewise_html()

    # Consistent brand palette
    assert "#020930" in html_bundle
    assert "#F2F2F2" in html_bundle
    assert "#FF5A1F" in html_bundle

    # Required CSV upload gate present & 3D logo embedded
    assert 'id="uploadGate"' in html_bundle
    assert 'id="gateCsvInput"' in html_bundle
    assert 'aria-label="ExpenseWise 3D Symbol"' in html_bundle

    # Separate multi-page views for each distinct part of the app
    for page in ("overview", "categories", "forecast", "cleanup", "transactions", "team"):
        assert f'data-page="{page}"' in html_bundle, f"Missing separate page: {page}"

    # All 3 team members credited cleanly
    for member in ("Abdul Ahad", "Muhammad Abdullah", "Abdur Rehman Jadoon"):
        assert member in html_bundle, f"Missing team member: {member}"

    # No sample CSV option and no university/course identifiers
    forbidden_terms = [
        "COMSATS",
        "FA23-BCS",
        "Sample Personal Finance CSV",
        "window.__EXPENSEWISE_PAYLOAD__",
    ]
    for term in forbidden_terms:
        assert term not in html_bundle, f"Unexpected course/sample term still in UI: {term}"


def test_schema_normalization_accepts_kaggle_style_headers() -> None:
    csv_text = (
        "Date,Subcategory,Note,Value,Income/Expense,Mode\n"
        "2026-01-05,Groceries,Weekly items,2400,Expense,Cash\n"
        "2026-01-01,Salary,Monthly pay,60000,Income,Bank\n"
    )
    df = load_finance_csv(io.StringIO(csv_text))
    assert list(df.columns[:6]) == [
        "transaction_date",
        "category",
        "description",
        "amount",
        "transaction_type",
        "payment_method",
    ]
    assert len(df) == 2


def test_category_and_payment_standardization() -> None:
    assert standardize_category("Groceries", "Expense") == "Food"
    assert standardize_category("Uber/Indrive", "Expense") == "Transport"
    assert standardize_category("Books & Notes", "Expense") == "Education"
    assert standardize_category("Internet Bill", "Expense") == "Bills"
    assert standardize_category("Daraz", "Expense") == "Shopping"
    assert standardize_category(None, "Expense", "University cafeteria lunch") == "Food"
    assert standardize_category("Allowance", "Income") == "Income"
    assert standardize_payment_method("EasyPaisa/JazzCash") == "Mobile Wallet"
    assert standardize_payment_method(None) == "Cash"


def test_compact_pkr_formatter_prevents_truncation() -> None:
    compact, sub = format_pkr_compact(1_605_450)
    assert compact == "Rs. 1.61M"
    assert sub == "Exact: Rs. 1,605,450"

    small, small_sub = format_pkr_compact(58_420)
    assert small == "Rs. 58,420"
    assert small_sub == ""
    assert format_pkr_exact(2_006_120) == "Rs. 2,006,120"


def test_full_preprocessing_and_monthly_totals() -> None:
    raw_df = generate_raw_dataset(seed=42)
    norm_df = normalize_schema(raw_df)
    clean_df, report = preprocess_transactions(norm_df)

    assert report.initial_rows == len(raw_df)
    assert report.duplicates_removed >= 14
    assert report.invalid_rows_dropped == 6
    assert report.missing_categories_imputed > 0
    assert report.missing_payment_methods_imputed > 0
    assert report.formatted_amounts_fixed > 0
    assert report.categories_standardized > 0
    assert clean_df["amount"].isna().sum() == 0
    assert clean_df["transaction_date"].isna().sum() == 0
    assert (clean_df["amount"] > 0).all()

    monthly_df = calculate_monthly_totals(clean_df)
    assert len(monthly_df) == 24
    assert (monthly_df["total_income"] > 0).all()
    assert (monthly_df["total_expense"] > 0).all()
    assert pytest.approx(
        (monthly_df["total_income"] - monthly_df["total_expense"]).to_numpy()
    ) == monthly_df["remaining_balance"].to_numpy()


def test_eda_summaries_and_interactive_plotly_charts() -> None:
    clean_df, _ = preprocess_transactions(normalize_schema(generate_raw_dataset(seed=7)))
    monthly_df = calculate_monthly_totals(clean_df)
    cat_df = compute_category_summary(clean_df)
    pay_df = compute_payment_summary(clean_df)
    summary = compute_financial_summary(clean_df, monthly_df, cat_df)

    assert not cat_df.empty
    assert pytest.approx(cat_df["share_pct"].sum(), rel=1e-4) == 100.0
    assert not pay_df.empty
    assert summary.months_count == 24
    assert summary.highest_spending_category in set(cat_df["category"])

    figs = [
        plot_income_vs_expense_bar(monthly_df),
        plot_category_bar(cat_df),
        plot_category_pie(cat_df),
        plot_monthly_spending_line(monthly_df),
        plot_category_trends_line(clean_df),
    ]
    for fig in figs:
        assert isinstance(fig, go.Figure)
        assert len(fig.data) >= 1


def test_linear_regression_prediction_and_plotly_forecast_visual() -> None:
    clean_df, _ = preprocess_transactions(normalize_schema(generate_raw_dataset(seed=42)))
    monthly_df = calculate_monthly_totals(clean_df)

    result = train_and_predict_expenditure(monthly_df, forecast_months=3)
    assert len(result.forecast_df) == 3
    assert result.next_month_label == "2027-01"
    assert result.next_month_prediction > 0
    assert result.train_mae >= 0
    assert result.test_mae is not None and result.test_mae >= 0
    assert result.full_mae >= 0
    assert result.monthly_slope > 0

    fig = plot_expenditure_forecast(result)
    assert isinstance(fig, go.Figure)
    assert fig.layout.legend.orientation == "h"
    assert fig.layout.legend.y == 1.12
    trace_colors = {
        getattr(t.line, "color", None) for t in fig.data if hasattr(t, "line") and t.line is not None
    }
    assert MIDNIGHT_NAVY in trace_colors
    assert SAFETY_ORANGE in trace_colors


def test_prediction_rejects_too_few_months() -> None:
    tiny_df = pd.DataFrame(
        {
            "year_month": ["2026-01", "2026-02"],
            "month_start": pd.to_datetime(["2026-01-01", "2026-02-01"]),
            "month_index": [1, 2],
            "total_income": [50000.0, 50000.0],
            "total_expense": [35000.0, 36000.0],
            "remaining_balance": [15000.0, 14000.0],
        }
    )
    with pytest.raises(ValueError, match="At least 3 months"):
        train_and_predict_expenditure(tiny_df)
