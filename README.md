<div align="center">

<img src="assets/expensewise_logo.svg" alt="ExpenseWise 3D Symbol" width="96" height="96" />

# ExpenseWise

**Personal Expense Analytics, Automated CSV Cleanup & Monthly Spending Forecast**

[![Python](https://img.shields.io/badge/Python-3.10%2B-020930?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Multi--Page%20App-FF5A1F?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-Linear%20Regression-020930?style=for-the-badge&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![Pandas](https://img.shields.io/badge/Pandas-Data%20Pipeline-020930?style=for-the-badge&logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Tests](https://img.shields.io/badge/Pytest-11%2F11%20Passing-059669?style=for-the-badge&logo=pytest&logoColor=white)](tests/test_pipeline.py)

*Drop in any Kaggle personal finance CSV or expense tracker export—ExpenseWise automatically cleans duplicates, repairs misspelled categories, visualizes where your money goes, and forecasts upcoming monthly spending.*

</div>

---

## Why ExpenseWise?

Most personal finance spreadsheets are messy: mixed `DD/MM/YYYY` and `MM/DD/YYYY` dates, duplicate exports, missing categories, currency symbols (`$`, `₹`, `Rs.`), and inconsistent spellings like `Educaton` or `Utilties`. **ExpenseWise** turns raw CSVs into immediate clarity through a focused, clutter-free **multi-page web experience**—no hardcoded sample data and no bank logins required.

---

## Key Capabilities

| Feature | What It Does |
| :--- | :--- |
| **Universal Kaggle CSV Upload** | RFC-4180 CSV parser auto-detects headers (`Date`, `Category`, `Amount`, `Debit/Credit`, `Type`, `Mode`), currency symbols (`$`, `Rs.`, `₹`, `€`, `£`), and day-first vs. month-first dates—with a guided column matcher for custom files. |
| **Automatic Data Cleanup** | Removes exact duplicates, skips invalid/empty rows, normalizes dates and amounts, infers missing categories, and repairs category typos using **Levenshtein edit distance**. |
| **Outlier Detection & Removal** | Per-category **IQR** outlier engine (`3×` / `1.5×` fences with 10% median spread floor) with live **Remove**, **Cap at Limit**, and **Keep All** modes, log-scale strip plot, and live Before/After MAE comparison. |
| **Adaptive Overview** | Tracks monthly income, spending, net savings, and a dynamically scaled **Monthly Budget Goal** slider. Automatically adapts when an expenses-only CSV is uploaded. |
| **Category Intelligence** | Interactive ranked horizontal bar charts, proportional donut breakdown, click-to-inspect category modals, and auto-generated plain-English spending takeaways. |
| **Monthly Spending Forecast** | Fits **Linear Regression** across chronological monthly totals, evaluates accuracy using an **80/20 chronological holdout Mean Absolute Error (MAE)**, and forecasts **1–6 months ahead** with an expected range cone. |
| **One-Click Clean Export** | Search, filter (`All / Expenses / Income`), log live transactions via the slide-over drawer, and download the cleaned CSV anytime. |

---

## System Architecture

```mermaid
flowchart LR
    A["User Kaggle CSV Upload"] --> B["RFC-4180 Parser &\nSchema Normalization"]
    B --> C["Deduplication, Date/Currency\nCleanup & Fuzzy Typo Repair"]
    C --> O["Per-Category IQR\nOutlier Removal / Capping"]
    O --> D["Monthly & Category\nAggregation (EDA)"]
    D --> E["Linear Regression &\nChronological Holdout MAE"]
    E --> F["7-Page Interactive\nStreamlit Web App"]
```

---

## Multi-Page Experience

Once you upload a CSV on the start screen, each stage of the workflow lives on its own dedicated page:

1. **Overview** — 4 adaptive KPI cards, Monthly Budget Goal slider, and Monthly Bars / Trend Line cashflow chart.
2. **Categories** — Top Spending Categories bar chart, Category Share donut, click-to-inspect details, and plain-English takeaways.
3. **Forecast** — Interactive `1–6 Months` Linear Regression forecast chart, upcoming monthly estimates, and plain-English reliability card (`MAE`).
4. **Data Cleanup** — Transparent audit of original rows, duplicates removed, incomplete rows skipped, categories tidied, and sample cleaned rows.
5. **Outliers** — Dedicated per-category IQR outlier page with live `Remove / Cap / Keep All` and `3× / 1.5×` sensitivity toggles, log-scale category strip plot, flagged transaction table, and live Before/After MAE impact.
6. **Transactions** — Instant search, type filter, live `+ Add Entry` slide-over drawer, and **Download Cleaned CSV**.
7. **Team** — Contributors and architectural ownership.

---

## Included Kaggle Datasets & Verified Results

Four real-world Kaggle datasets are included in [`datasets/`](datasets/) so you can test ExpenseWise immediately:

| Dataset | Raw Rows | Duplicates Removed | Outliers Flagged (`3× IQR`) | Holdout MAE (Before → After) |
| :--- | :---: | :---: | :---: | :---: |
| [`Personal_Finance_Dataset.csv`](datasets/Personal_Finance_Dataset.csv) | 1,500 | 0 | 0 (0.0%) | `$4,594` → `$4,594` |
| [`realistic_monthly_forecast_demo.csv`](datasets/realistic_monthly_forecast_demo.csv) | 180 | 0 | 0 (0.0%) | `$29.44` → `$29.44` (`R² = 0.98`) |
| [`Daily Household Transactions.csv`](datasets/Daily%20Household%20Transactions.csv) | 2,461 | 62 | 272 (11.3%) | `₹127,261` → `₹6,392` (**-95.0%**) |
| [`budgetwise_synthetic_dirty.csv`](datasets/budgetwise_synthetic_dirty.csv) | 15,836 | 829 | 560 (3.9%) | `718,665` → `7,131` (**-99.0%**) |
| [`budgetwise_finance_dataset.csv`](datasets/budgetwise_finance_dataset.csv) | 15,900 | 900 | 706 (5.0%) | `1.07B` → `79,583` (**-100.0%**) |

---

## Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/argentium0/ExpenseWise.git
cd ExpenseWise
```

### 2. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 3. Launch ExpenseWise
```bash
python -m streamlit run app.py
```

Open `http://localhost:8501` in your browser and select any CSV from [`datasets/`](datasets/)—or upload your own Kaggle personal finance CSV.

### 4. Run Automated Tests
```bash
python -m pytest -v
```

---

## Project Structure

```text
ExpenseWise/
├── app.py                              # Full-viewport Streamlit entry point
├── requirements.txt                    # Python dependencies
├── assets/
│   └── expensewise_logo.svg            # Standalone 3D geometric symbol logo
├── datasets/                           # 4 real-world Kaggle CSV datasets
├── docs/
│   ├── ExpenseWise_Technical_Report.pdf
│   ├── ExpenseWise_Simple_Project_Guide.pdf
│   └── ExpenseWise_Viva_Voce.pdf
├── scripts/
│   ├── generate_dataset.py             # Reproducible synthetic test dataset generator
│   └── export_docs_pdf.py              # Publication-grade PDF exporter
├── src/
│   ├── data_loader.py                  # CSV ingestion & flexible column mapping
│   ├── categorization.py               # Category & payment standardization
│   ├── preprocessing.py                # Cleaning pipeline & monthly aggregation
│   ├── analysis.py                     # KPIs & interactive Plotly chart builders
│   ├── prediction.py                   # Linear Regression & holdout MAE evaluation
│   └── frontend/                       # Multi-page HTML/CSS/JS application bundle
└── tests/
    └── test_pipeline.py                # Automated pytest verification suite
```

---

## Visual Design System

| Token | Hex | Usage |
| :--- | :---: | :--- |
| **Midnight Navy** | `#020930` | Primary headings, data series, active navigation, 3D logo facets |
| **Moon White** | `#F2F2F2` | Application canvas, soft card surfaces, neutral badges |
| **Safety Orange** | `#FF5A1F` | Primary CTAs, ML forecast trajectory, `±MAE` band, top-driver highlights |

---

## Documentation

- **Technical Report (PDF & MD):** [`docs/ExpenseWise_Technical_Report.pdf`](docs/ExpenseWise_Technical_Report.pdf) · [`Markdown`](docs/ExpenseWise_Technical_Report.md)
- **Detailed Technical Expertise Guide (PDF & MD):** [`docs/ExpenseWise_Detailed_Technical_Guide.pdf`](docs/ExpenseWise_Detailed_Technical_Guide.pdf) · [`Markdown`](docs/ExpenseWise_Detailed_Technical_Guide.md)
- **Simple Project Guide (PDF & MD):** [`docs/ExpenseWise_Simple_Project_Guide.pdf`](docs/ExpenseWise_Simple_Project_Guide.pdf) · [`Markdown`](docs/ExpenseWise_Simple_Project_Guide.md)
- **Technical Viva Voce Guide (PDF & MD):** [`docs/ExpenseWise_Viva_Voce.pdf`](docs/ExpenseWise_Viva_Voce.pdf) · [`Markdown`](docs/ExpenseWise_Viva_Voce.md)

---

## Contributors

| Contributor | Role |
| :--- | :--- |
| **Muhammad Abdullah** | Spending Forecast Engine, Linear Regression & Holdout MAE Modeling |
| **Abdul Ahad** | Overview Analytics, Multi-Page UI/UX & 3D Brand Identity |
| **Abdur Rehman Jadoon** | Universal CSV Parser, Data Cleanup Pipeline & Fuzzy Category Repair |
