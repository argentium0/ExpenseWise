"""Compare forecast accuracy with and without outlier handling on every dataset.

Usage:
    python scripts/benchmark_outliers.py [--multiplier 3.0] [--method remove]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data_loader import load_finance_csv  # noqa: E402
from src.outliers import handle_outliers  # noqa: E402
from src.prediction import train_and_predict_expenditure  # noqa: E402
from src.preprocessing import calculate_monthly_totals, preprocess_transactions  # noqa: E402


def _mae(df):
    result = train_and_predict_expenditure(calculate_monthly_totals(df), forecast_months=3)
    return result.test_mae if result.test_mae is not None else result.full_mae


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--multiplier", type=float, default=3.0)
    parser.add_argument("--method", default="remove", choices=["remove", "cap", "off"])
    args = parser.parse_args()

    header = f"{'Dataset':<42}{'Rows':>8}{'Outliers':>10}{'Share':>8}{'MAE before':>18}{'MAE after':>18}{'Change':>9}"
    print(f"method={args.method}  k={args.multiplier}")
    print(header)
    print("-" * len(header))
    for csv_path in sorted((ROOT / "datasets").glob("*.csv")):
        clean, _ = preprocess_transactions(load_finance_csv(csv_path))
        handled, rep, _ = handle_outliers(clean, method=args.method, multiplier=args.multiplier)
        before, after = _mae(clean), _mae(handled)
        change = (after - before) / before * 100 if before else 0.0
        print(
            f"{csv_path.name:<42}{rep.rows_checked:>8,}{rep.outliers_detected:>10,}"
            f"{rep.outlier_share_pct:>7.2f}%{before:>18,.2f}{after:>18,.2f}{change:>8.1f}%"
        )


if __name__ == "__main__":
    main()
