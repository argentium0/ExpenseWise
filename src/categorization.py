"""Module 3: Expense Categorization & Standardization.

Standardizes noisy or inconsistent category labels and infers missing categories
from transaction descriptions into ExpenseWise's canonical categories.
"""

from __future__ import annotations

import pandas as pd

STANDARD_EXPENSE_CATEGORIES = [
    "Food",
    "Transport",
    "Education",
    "Bills",
    "Shopping",
    "Healthcare",
    "Other",
]

STANDARD_INCOME_CATEGORIES = [
    "Income",
]

# Lowercase alias -> canonical category mapping
CATEGORY_ALIAS_MAP: dict[str, str] = {
    # Food
    "food": "Food",
    "food & dining": "Food",
    "groceries": "Food",
    "grocery": "Food",
    "cafeteria": "Food",
    "dining": "Food",
    "dining out": "Food",
    "restaurant": "Food",
    "restaurants": "Food",
    "snacks": "Food",
    # Transport
    "transport": "Transport",
    "transportation": "Transport",
    "fuel": "Transport",
    "petrol": "Transport",
    "ride share": "Transport",
    "bus / van": "Transport",
    "uber/indrive": "Transport",
    "uber": "Transport",
    "careem": "Transport",
    "indrive": "Transport",
    "commute": "Transport",
    "travel": "Transport",
    # Education
    "education": "Education",
    "books & notes": "Education",
    "books": "Education",
    "printing": "Education",
    "course fee": "Education",
    "tuition": "Education",
    "university": "Education",
    "stationery": "Education",
    # Bills
    "bills": "Bills",
    "bills & utilities": "Bills",
    "utilities": "Bills",
    "utility": "Bills",
    "internet bill": "Bills",
    "internet": "Bills",
    "mobile package": "Bills",
    "electricity": "Bills",
    "rent": "Bills",
    "subscription": "Bills",
    # Shopping
    "shopping": "Shopping",
    "clothing": "Shopping",
    "clothes": "Shopping",
    "electronics": "Shopping",
    "online order": "Shopping",
    "daraz": "Shopping",
    "apparel": "Shopping",
    "personal care": "Shopping",
    # Healthcare
    "healthcare": "Healthcare",
    "medical": "Healthcare",
    "pharmacy": "Healthcare",
    "health": "Healthcare",
    "hospital": "Healthcare",
    # Income
    "income": "Income",
    "salary": "Income",
    "allowance": "Income",
    "monthly stipend": "Income",
    "stipend": "Income",
    "freelance": "Income",
    "tutoring": "Income",
    "part-time income": "Income",
    "bonus": "Income",
}

DESCRIPTION_KEYWORD_RULES: list[tuple[tuple[str, ...], str]] = [
    (("cafeteria", "grocery", "lunch", "dinner", "breakfast", "bakery", "ration", "food", "snack"), "Food"),
    (("bus", "fuel", "indrive", "uber", "ride", "transport", "ticket", "fare"), "Transport"),
    (("photocopy", "printing", "book", "course", "stationery", "semester", "tuition", "university"), "Education"),
    (("mobile", "internet", "wi-fi", "wifi", "electricity", "utility", "bill", "subscription"), "Bills"),
    (("shirt", "apparel", "usb", "shoes", "care", "marketplace", "shopping", "order"), "Shopping"),
    (("pharmacy", "medicine", "clinic", "vitamin", "doctor", "medical"), "Healthcare"),
    (("allowance", "stipend", "salary", "freelance", "tutoring", "payout"), "Income"),
]

PAYMENT_METHOD_MAP: dict[str, str] = {
    "cash": "Cash",
    "debit card": "Debit Card",
    "credit card": "Credit Card",
    "card": "Debit Card",
    "bank transfer": "Bank Transfer",
    "bank": "Bank Transfer",
    "online transfer": "Bank Transfer",
    "mobile wallet": "Mobile Wallet",
    "easypaisa/jazzcash": "Mobile Wallet",
    "easypaisa": "Mobile Wallet",
    "jazzcash": "Mobile Wallet",
    "wallet": "Mobile Wallet",
}


def infer_category_from_text(text: object) -> str | None:
    """Infer canonical category using description keywords when category is missing."""
    if pd.isna(text):
        return None
    lowered = str(text).strip().lower()
    if not lowered:
        return None
    for keywords, target_category in DESCRIPTION_KEYWORD_RULES:
        if any(kw in lowered for kw in keywords):
            return target_category
    return None


def standardize_category(raw_category: object, transaction_type: str, description: object = None) -> str:
    """Map raw category strings (or missing values) into canonical ExpenseWise categories."""
    tx_type = str(transaction_type).strip().title()
    if tx_type == "Income":
        return "Income"

    if not pd.isna(raw_category):
        cleaned = str(raw_category).strip().lower()
        if cleaned in CATEGORY_ALIAS_MAP:
            mapped = CATEGORY_ALIAS_MAP[cleaned]
            return "Other" if mapped == "Income" and tx_type == "Expense" else mapped

    inferred = infer_category_from_text(description)
    if inferred is not None:
        return "Other" if inferred == "Income" and tx_type == "Expense" else inferred

    if not pd.isna(raw_category) and str(raw_category).strip():
        title_cat = str(raw_category).strip().title()
        if title_cat in STANDARD_EXPENSE_CATEGORIES:
            return title_cat
    return "Other"


def standardize_payment_method(raw_method: object) -> str:
    """Normalize payment method labels and impute missing values as 'Cash'."""
    if pd.isna(raw_method) or not str(raw_method).strip():
        return "Cash"
    cleaned = str(raw_method).strip().lower()
    return PAYMENT_METHOD_MAP.get(cleaned, str(raw_method).strip().title())
