"""Data Preprocessing Pipeline.

Cleans and organizes raw personal finance records:
1. Handling missing values (imputing recoverable categories/payment methods, dropping invalid dates/amounts)
2. Removing duplicate records
3. Correcting date and amount formats
4. Standardizing expense categories and transaction types
5. Organizing income and expense records chronologically
6. Calculating monthly totals
"""

from __future__ import annotations

from dataclasses import dataclass
import re
import numpy as np
import pandas as pd

from src.categorization import standardize_category, standardize_payment_method


@dataclass(frozen=True)
class PreprocessingReport:
    """Audit metrics documenting data cleaning impact."""

    initial_rows: int
    duplicates_removed: int
    invalid_rows_dropped: int
    missing_categories_imputed: int
    missing_payment_methods_imputed: int
    formatted_amounts_fixed: int
    categories_standardized: int
    final_rows: int


_AMOUNT_CLEAN_RE = re.compile(r"[^0-9.\-]+")


def _parse_amount(val: object) -> tuple[float, bool]:
    """Parse messy currency strings (e.g., 'Rs. 1,450', '-600.00') to positive float."""
    if pd.isna(val):
        return np.nan, False
    if isinstance(val, (int, float, np.number)):
        num = float(val)
        if np.isnan(num) or num == 0:
            return np.nan, False
        return abs(num), num < 0

    raw_str = str(val)
    cleaned = _AMOUNT_CLEAN_RE.sub("", raw_str)
    if not cleaned or cleaned in {".", "-", "-."}:
        return np.nan, False
    try:
        num = float(cleaned)
    except ValueError:
        return np.nan, False
    if num == 0:
        return np.nan, False

    was_reformatted = (raw_str.strip() != f"{abs(num):.2f}") and (raw_str.strip() != str(abs(num)))
    return abs(num), was_reformatted


def _parse_flexible_dates(series: pd.Series) -> pd.Series:
    """Parse mixed date formats safely into pandas Timestamps."""
    parsed = pd.to_datetime(series, format="mixed", dayfirst=True, errors="coerce")
    return parsed


def _normalize_transaction_type(val: object) -> str:
    if pd.isna(val):
        return "Expense"
    lowered = str(val).strip().lower()
    if lowered in {"income", "credit", "inflow", "deposit", "earning"}:
        return "Income"
    return "Expense"


def preprocess_transactions(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, PreprocessingReport]:
    """Clean, standardize, and organize raw personal finance records."""
    df = raw_df.copy()
    initial_rows = len(df)

    # 1. Remove exact duplicate records first
    before_dedup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    duplicates_removed = before_dedup - len(df)

    # 2. Correct date formats
    df["transaction_date"] = _parse_flexible_dates(df["transaction_date"])

    # 3. Correct amount formats
    parsed_amounts = df["amount"].apply(_parse_amount)
    df["amount"] = [item[0] for item in parsed_amounts]
    formatted_amounts_fixed = int(sum(1 for item in parsed_amounts if item[1]))

    # 4. Drop unrecoverable missing/invalid dates or amounts
    valid_mask = df["transaction_date"].notna() & df["amount"].notna() & (df["amount"] > 0)
    invalid_rows_dropped = int((~valid_mask).sum())
    df = df.loc[valid_mask].copy()

    # 5. Normalize transaction type
    df["transaction_type"] = df["transaction_type"].apply(_normalize_transaction_type)

    # 6. Handle missing values & standardize categories and payment methods
    missing_categories_imputed = int(df["category"].isna().sum())
    missing_payment_methods_imputed = int(df["payment_method"].isna().sum())

    if "description" not in df.columns:
        df["description"] = ""
    df["description"] = df["description"].fillna("").astype(str).str.strip()

    raw_cats = df["category"].fillna("").astype(str).str.strip()
    df["category"] = [
        standardize_category(cat, tx_type, desc)
        for cat, tx_type, desc in zip(df["category"], df["transaction_type"], df["description"])
    ]
    categories_standardized = int(((raw_cats != "") & (raw_cats != df["category"])).sum())

    df["payment_method"] = df["payment_method"].apply(standardize_payment_method)

    # 7. Remove post-normalization logical duplicates (if identical rows had different whitespace/date formats)
    post_norm_before = len(df)
    df = df.drop_duplicates(
        subset=["transaction_date", "category", "description", "amount", "transaction_type", "payment_method"]
    ).copy()
    duplicates_removed += post_norm_before - len(df)

    # 8. Organize chronologically and derive month columns
    df = df.sort_values("transaction_date").reset_index(drop=True)
    df["year_month"] = df["transaction_date"].dt.to_period("M").astype(str)
    df["month_start"] = df["transaction_date"].dt.to_period("M").dt.to_timestamp()

    report = PreprocessingReport(
        initial_rows=initial_rows,
        duplicates_removed=duplicates_removed,
        invalid_rows_dropped=invalid_rows_dropped,
        missing_categories_imputed=missing_categories_imputed,
        missing_payment_methods_imputed=missing_payment_methods_imputed,
        formatted_amounts_fixed=formatted_amounts_fixed,
        categories_standardized=categories_standardized,
        final_rows=len(df),
    )
    return df, report


def calculate_monthly_totals(clean_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate cleaned transactions into monthly income, expenditure, and remaining balance."""
    if clean_df.empty:
        return pd.DataFrame(
            columns=[
                "year_month",
                "month_start",
                "month_index",
                "total_income",
                "total_expense",
                "remaining_balance",
                "savings_rate_pct",
                "expense_mom_change_pct",
            ]
        )

    grouped = (
        clean_df.groupby(["year_month", "month_start", "transaction_type"], as_index=False)["amount"]
        .sum()
        .pivot(index=["year_month", "month_start"], columns="transaction_type", values="amount")
        .fillna(0.0)
        .reset_index()
    )

    if "Income" not in grouped.columns:
        grouped["Income"] = 0.0
    if "Expense" not in grouped.columns:
        grouped["Expense"] = 0.0

    grouped = grouped.rename(columns={"Income": "total_income", "Expense": "total_expense"})
    grouped = grouped.sort_values("month_start").reset_index(drop=True)
    grouped["month_index"] = np.arange(1, len(grouped) + 1)
    grouped["remaining_balance"] = grouped["total_income"] - grouped["total_expense"]
    grouped["savings_rate_pct"] = np.where(
        grouped["total_income"] > 0,
        (grouped["remaining_balance"] / grouped["total_income"]) * 100.0,
        0.0,
    )
    grouped["expense_mom_change_pct"] = grouped["total_expense"].pct_change().fillna(0.0) * 100.0

    return grouped[
        [
            "year_month",
            "month_start",
            "month_index",
            "total_income",
            "total_expense",
            "remaining_balance",
            "savings_rate_pct",
            "expense_mom_change_pct",
        ]
    ]
