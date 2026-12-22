"""Module 1: Data Collection & CSV Schema Normalization.

Loads personal finance datasets from disk or uploaded file streams (including
custom or Kaggle CSV files) and maps column aliases into the canonical schema:
`transaction_date`, `category`, `amount`, `transaction_type`, `payment_method`, `description`.
"""

from __future__ import annotations

from pathlib import Path
from typing import BinaryIO, TextIO, Union
import pandas as pd

REQUIRED_CANONICAL_COLUMNS = (
    "transaction_date",
    "category",
    "amount",
    "transaction_type",
)

COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "transaction_date": ("transaction_date", "transaction date", "date", "tx_date", "datetime", "timestamp"),
    "category": ("category", "expense_category", "sub_category", "subcategory", "type_category"),
    "amount": ("amount", "amount_pkr", "amount (pkr)", "value", "cost", "price", "total"),
    "transaction_type": (
        "transaction_type",
        "transaction type",
        "type",
        "income/expense",
        "income_expense",
        "tx_type",
        "flow",
    ),
    "payment_method": (
        "payment_method",
        "payment method",
        "mode",
        "payment_mode",
        "account",
        "method",
    ),
    "description": ("description", "note", "notes", "remarks", "details", "narration", "title"),
}


def normalize_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize incoming CSV headers to canonical ExpenseWise column names."""
    out = df.copy()
    lower_to_actual = {str(col).strip().lower(): col for col in out.columns}

    rename_map: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        if canonical in out.columns:
            continue
        for alias in aliases:
            if alias in lower_to_actual:
                rename_map[lower_to_actual[alias]] = canonical
                break

    if rename_map:
        out = out.rename(columns=rename_map)

    # If transaction_type is absent, infer from signed amounts or category names
    if "transaction_type" not in out.columns and "category" in out.columns:
        income_terms = {"income", "salary", "allowance", "stipend", "freelance", "bonus"}
        out["transaction_type"] = out["category"].apply(
            lambda c: "Income" if str(c).strip().lower() in income_terms else "Expense"
        )

    missing = [col for col in REQUIRED_CANONICAL_COLUMNS if col not in out.columns]
    if missing:
        raise ValueError(
            f"CSV dataset is missing required column(s): {', '.join(missing)}. "
            f"Found columns: {', '.join(map(str, df.columns))}"
        )

    if "payment_method" not in out.columns:
        out["payment_method"] = "Cash"
    if "description" not in out.columns:
        out["description"] = ""

    ordered_cols = [
        "transaction_date",
        "category",
        "description",
        "amount",
        "transaction_type",
        "payment_method",
    ]
    extra_cols = [c for c in out.columns if c not in ordered_cols]
    return out[ordered_cols + extra_cols]


def load_finance_csv(source: Union[str, Path, BinaryIO, TextIO]) -> pd.DataFrame:
    """Load a personal finance CSV file and validate/normalize its schema."""
    raw_df = pd.read_csv(source)
    if raw_df.empty:
        raise ValueError("The provided CSV dataset contains no rows.")
    return normalize_schema(raw_df)
