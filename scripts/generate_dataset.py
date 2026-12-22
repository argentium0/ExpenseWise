"""Generate a realistic 24-month personal finance CSV dataset for ExpenseWise.

Creates `data/raw_personal_finance.csv` containing personal income and expense
records with intentional real-world data quality issues (missing values,
duplicate rows, mixed date/amount formats, and unstandardized category names)
so the Data Preprocessing pipeline (Proposal Section 5.2) can clean and audit them.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


def generate_raw_dataset(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    months = pd.date_range("2025-01-01", "2026-12-01", freq="MS")

    # Standard categories & realistic noisy aliases/descriptions
    expense_templates = {
        "Food": {
            "aliases": ["Food", "food ", "Groceries", "Cafeteria", "Dining Out", "FOOD"],
            "descriptions": [
                "University cafeteria lunch",
                "Weekly grocery shopping",
                "Dinner with friends",
                "Bakery and snacks",
                "Tea and breakfast",
                "Monthly ration items",
            ],
            "range": (350, 3200),
            "count_range": (12, 17),
        },
        "Transport": {
            "aliases": ["Transport", "transport", "Fuel", "Ride Share", "Bus / Van", "Uber/Indrive"],
            "descriptions": [
                "University bus fare",
                "Bike fuel refill",
                "Indrive ride to campus",
                "Public transport ticket",
                "Intercity bus travel",
            ],
            "range": (250, 2400),
            "count_range": (7, 11),
        },
        "Education": {
            "aliases": ["Education", "education ", "Books & Notes", "Printing", "Course Fee", "University"],
            "descriptions": [
                "Photocopy and lab manual printing",
                "Reference book purchase",
                "Online certification course",
                "Stationery and notebooks",
                "Semester project materials",
            ],
            "range": (500, 5500),
            "count_range": (3, 6),
        },
        "Bills": {
            "aliases": ["Bills", "Utilities", "Internet Bill", "Mobile Package", "Electricity", "bills "],
            "descriptions": [
                "Monthly mobile data bundle",
                "Shared internet / Wi-Fi bill",
                "Electricity & hostel utility share",
                "Cloud storage subscription",
            ],
            "range": (800, 4800),
            "count_range": (3, 5),
        },
        "Shopping": {
            "aliases": ["Shopping", "shopping", "Clothing", "Electronics", "Online Order", "Daraz"],
            "descriptions": [
                "Casual shirt and apparel",
                "USB drive and accessories",
                "Shoes and daily wear",
                "Personal care items",
                "Online marketplace order",
            ],
            "range": (700, 5800),
            "count_range": (2, 5),
        },
        "Healthcare": {
            "aliases": ["Healthcare", "Medical", "Pharmacy", "Health"],
            "descriptions": [
                "Pharmacy medicine purchase",
                "Clinic consultation",
                "Vitamins and first aid",
            ],
            "range": (400, 3000),
            "count_range": (1, 3),
        },
    }

    payment_methods = ["Cash", "Debit Card", "Bank Transfer", "Mobile Wallet"]
    noisy_payment_methods = ["Cash", "cash ", "Debit Card", "Bank Transfer", "EasyPaisa/JazzCash", "Mobile Wallet"]

    records: list[dict[str, object]] = []

    for m_idx, month_start in enumerate(months):
        days_in_month = month_start.days_in_month
        # Gentle inflation / spending growth factor (~1.1% per month) + small seasonal effect
        growth = 1.0 + 0.0115 * m_idx
        is_semester_start = month_start.month in (2, 9)

        # 1. Monthly primary allowance / stipend income
        base_income = round((52000 * (1.0 + 0.009 * m_idx) + rng.normal(0, 1500)) / 50) * 50
        records.append(
            {
                "transaction_date": (month_start + pd.Timedelta(days=int(rng.integers(0, 3)))).strftime("%Y-%m-%d"),
                "category": rng.choice(["Allowance", "Income", "Monthly Stipend"]),
                "description": "Monthly allowance and stipend transfer",
                "amount": f"{base_income:.2f}",
                "transaction_type": "Income",
                "payment_method": "Bank Transfer",
            }
        )

        # 2. Occasional freelance / tutoring income
        if rng.random() < 0.72:
            side_income = round(rng.uniform(6000, 16000) * (1.0 + 0.008 * m_idx) / 50) * 50
            records.append(
                {
                    "transaction_date": (month_start + pd.Timedelta(days=int(rng.integers(10, 25)))).strftime("%Y-%m-%d"),
                    "category": rng.choice(["Freelance", "Tutoring", "Part-time Income"]),
                    "description": "Freelance coding / tutoring payout",
                    "amount": f"{side_income:.2f}",
                    "transaction_type": rng.choice(["Income", "income "]),
                    "payment_method": rng.choice(["Bank Transfer", "Mobile Wallet"]),
                }
            )

        # 3. Monthly expense transactions across categories
        for std_cat, spec in expense_templates.items():
            low_c, high_c = spec["count_range"]
            n_tx = int(rng.integers(low_c, high_c + 1))
            if std_cat == "Education" and is_semester_start:
                n_tx += 2

            for _ in range(n_tx):
                day_offset = int(rng.integers(0, days_in_month))
                tx_date = month_start + pd.Timedelta(days=day_offset)

                # Introduce mixed date formats in ~12% of rows
                fmt_roll = rng.random()
                if fmt_roll < 0.06:
                    date_str = tx_date.strftime("%d/%m/%Y")
                elif fmt_roll < 0.11:
                    date_str = tx_date.strftime("%b %d, %Y")
                else:
                    date_str = tx_date.strftime("%Y-%m-%d")

                low_amt, high_amt = spec["range"]
                raw_amt = rng.uniform(low_amt, high_amt) * growth
                if std_cat == "Education" and is_semester_start:
                    raw_amt *= 1.25
                rounded_amt = max(100.0, round(raw_amt / 10) * 10)

                # Introduce messy amount formatting in ~10% of rows
                amt_roll = rng.random()
                if amt_roll < 0.04:
                    amt_str: object = f"Rs. {rounded_amt:,.0f}"
                elif amt_roll < 0.08:
                    amt_str = f" {rounded_amt:,.2f} "
                elif amt_roll < 0.10:
                    amt_str = f"-{rounded_amt:.2f}"  # negative sign for expense
                else:
                    amt_str = f"{rounded_amt:.2f}"

                cat_label: object = rng.choice(spec["aliases"]) if rng.random() < 0.35 else std_cat
                desc = str(rng.choice(spec["descriptions"]))
                pay_method: object = rng.choice(noisy_payment_methods if rng.random() < 0.25 else payment_methods)

                # Inject recoverable missing values (~2.5% category missing, ~3% payment_method missing)
                if rng.random() < 0.025:
                    cat_label = np.nan
                if rng.random() < 0.03:
                    pay_method = np.nan

                records.append(
                    {
                        "transaction_date": date_str,
                        "category": cat_label,
                        "description": desc,
                        "amount": amt_str,
                        "transaction_type": rng.choice(["Expense", "expense", "EXPENSE"]) if rng.random() < 0.15 else "Expense",
                        "payment_method": pay_method,
                    }
                )

    df = pd.DataFrame(records)

    # Inject a handful of corrupted/incomplete rows (missing amount or date) to test row dropping
    corrupt_indices = rng.choice(df.index, size=6, replace=False)
    df.loc[corrupt_indices[:3], "amount"] = np.nan
    df.loc[corrupt_indices[3:], "transaction_date"] = np.nan

    # Inject 14 exact duplicate rows to test duplicate removal
    dup_sample = df.dropna(subset=["amount", "transaction_date"]).sample(n=14, random_state=seed)
    df = pd.concat([df, dup_sample], ignore_index=True)

    # Shuffle slightly while keeping rough chronological feel
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return df


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    data_dir = project_root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    out_path = data_dir / "raw_personal_finance.csv"

    df = generate_raw_dataset(seed=42)
    df.to_csv(out_path, index=False)
    print(f"Generated raw dataset with {len(df)} records at: {out_path}")


if __name__ == "__main__":
    main()
