# ExpenseWise — Detailed Technical Expertise Project Guide

**Step-by-Step Engineering Handbook: Architecture, Algorithms, Data Pipeline, ML Forecasting & Verification**

| Field | Details |
| :--- | :--- |
| **Project** | ExpenseWise — Personal Expense Analysis & Monthly Expenditure Prediction |
| **Course / Subject** | Data Science Fundamentals |
| **Instructor** | Dr. Fiaz Gul |
| **Team Members** | **Muhammad Abdullah** (`FA23-BCS-051`)<br>**Abdul Ahad** (`FA23-BCS-005`)<br>**Abdur Rehman Jadoon** (`FA23-BCS-006`) |
| **Repository** | `https://github.com/argentium0/ExpenseWise` |

---

## How to Use This Guide

This document is the complete **engineering walkthrough** of ExpenseWise. Whereas the *Simple Project Guide* explains what the app does in plain English, this handbook walks step-by-step through **every technical decision, data structure, mathematical formula, edge case, verification command, and extension point** across the entire codebase—from environment setup to GitHub deployment.

---

## Step 1: Environment Setup & Repository Architecture

### 1.1 Local Environment Initialization
ExpenseWise targets **Python 3.10+** (verified on Python `3.13.0`). Always isolate dependencies in a virtual environment before running or modifying the pipeline:

```powershell
git clone https://github.com/argentium0/ExpenseWise.git
cd ExpenseWise
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 1.2 Dependency Graph (`requirements.txt`)

| Package | Version Floor | Exact Responsibility |
| :--- | :---: | :--- |
| `pandas` | `>=2.2.0` | DataFrame ingestion, mixed-date parsing, deduplication, groupby aggregations |
| `numpy` | `>=1.26.0` | Vectorized array operations, linear interpolation, non-negativity clipping |
| `scikit-learn` | `>=1.4.0` | `LinearRegression` (OLS solver) and `mean_absolute_error` / `r2_score` |
| `plotly` | `>=5.20.0` | Interactive executive bar, donut, line, forecast, and log-scale outlier charts |
| `matplotlib` | `>=3.8.0` | Retained in `requirements.txt` for compatibility with headless plotting scripts |
| `streamlit` | `>=1.35.0` | Local web server, caching (`@st.cache_data`), and `st.iframe` full-viewport delivery |
| `pytest` | `>=8.0.0` | Automated unit and integration test suite (`tests/test_pipeline.py`) |

### 1.3 Module Dependency Architecture

```text
app.py  (Streamlit entry point, mtime-keyed cache, full-viewport st.iframe shell)
  └── src/frontend/builder.py  (Compiles HTML + CSS + JS + base64 3D SVG logo)
        ├── assets/expensewise_logo.svg   (Standalone isometric 3D geometric symbol)
        ├── src/frontend/template_50.html (Upload Gate + 7 separate page views)
        ├── src/frontend/styles_50.css    (Midnight Navy / Moon White / Safety Orange tokens)
        └── src/frontend/app_50.js        (Client CSV parser, cleaner, IQR engine, OLS ML, SVG charts)

Python Analytics & Verification Backend (used by scripts, benchmarks & pytest):
  ├── src/data_loader.py       (CSV ingestion & schema normalization)
  ├── src/categorization.py    (Canonical category & payment channel rules)
  ├── src/preprocessing.py     (6-step cleaner, PreprocessingReport, monthly totals)
  ├── src/outliers.py          (Per-category IQR detection, remove/cap/off, OutlierReport, log strip plot)
  ├── src/analysis.py          (FinancialSummary KPIs, category/payment summaries, Plotly EDA charts)
  ├── src/prediction.py        (OLS LinearRegression, 80/20 chronological holdout MAE, forecast plot)
  └── src/chart_theme.py       (Shared Midnight Navy / Safety Orange Plotly layout tokens)
```

---

## Step 2: Universal CSV Ingestion & Schema Normalization

**Files:** `src/data_loader.py` (Python) and `parseCsvGrid()` / `autoDetectColumns()` in `src/frontend/app_50.js` (Browser).

### 2.1 Why Naive `line.split(",")` Fails on Real Kaggle CSVs
Real-world financial CSV exports break naive comma-splitting in four ways:
1. **Quoted commas inside amounts:** `"$1,450.50"` splits into `"$1` and `450.50"`.
2. **Quoted commas inside descriptions:** `"Groceries, vegetables & milk"` shifts all downstream columns.
3. **UTF-8 Byte Order Marks (`\uFEFF`):** Prepended by Excel/Windows exports, corrupting the first header (`"\uFEFFDate"` fails `"date"` lookup).
4. **Alternative delimiters:** European exports frequently separate columns with `;` or `\t`.

### 2.2 RFC-4180 State-Machine Tokenizer (`parseCsvGrid`)
The browser parser resolves all four cases in a single linear pass ($\mathcal{O}(n)$ over file characters):
1. Strips `\uFEFF` BOM from character 0.
2. Inspects the first line *outside double quotes* to count `,`, `;`, and `\t` and locks onto the winning delimiter.
3. Tracks an `inQuotes` boolean; handles escaped literal quotes `""` inside quoted strings; splits rows cleanly on `\r\n`, `\n`, or `\r` only when `inQuotes === false`; discards empty trailing lines.

### 2.3 Canonical Schema & Automatic Alias Detection
Every incoming dataset is normalized into six canonical fields:

| Canonical Field | Auto-Detected Header Aliases (Case-Insensitive) | Fallback Behavior |
| :--- | :--- | :--- |
| `transaction_date` | `date`, `transaction_date`, `tx_date`, `datetime`, `timestamp`, `posted date`, `day` | Opens interactive **Match Your CSV Columns** UI |
| `amount` | `amount`, `value`, `cost`, `price`, `total`, `spend`, `inr`, `usd`, `pkr`, OR paired `debit`/`credit` (`withdrawal`/`deposit`) | Opens interactive **Match Your CSV Columns** UI |
| `category` | `category`, `subcategory`, `sub_category`, `expense_category`, `group`, `bucket`, `department` | Inferred from description keywords or set to `Other` |
| `transaction_type` | `type`, `transaction_type`, `income/expense`, `flow`, `dr/cr`, `direction` | Inferred from `Debit`/`Credit` columns, income category keywords, or defaults to `Expense` |
| `payment_method` | `payment_method`, `mode`, `payment_mode`, `account`, `channel`, `method` | Defaults to `Cash` (Python) / `Unspecified` (Browser) |
| `description` | `description`, `transaction description`, `note`, `notes`, `narration`, `merchant`, `title` | Defaults to `"{category} entry"` |

---

## Step 3: Deterministic Data Cleaning & Fuzzy Category Repair

**Files:** `src/preprocessing.py`, `src/categorization.py`, and `ingestMappedCsv()` / `tidyCategory()` in `src/frontend/app_50.js`.

### 3.1 Exact 6-Stage Cleaning Order (and Why Order Matters)
1. **Exact Duplicate Removal First:** Purges identical repeated lines before parsing so duplicate rows are never double-counted in missing-value or formatting counters.
2. **Column-Aware Date Normalization (`detectDayFirst`):**
   - Scans up to 250 sample rows to count how often the first numeric token exceeds `12` (`firstGt12`, e.g., `20/09/2018`) vs. the second token (`secondGt12`, e.g., `03/24/2022`).
   - Resolves `YYYY-MM-DD`, `DD/MM/YYYY`, `MM/DD/YYYY`, 2-digit years (`31-12-23` → `2023-12-31`), and text dates (`December 22 2021`) into canonical ISO-8601 `YYYY-MM-DD` and monthly key `YYYY-MM`.
   - *Why column-level detection matters:* JavaScript's native `new Date("02/09/2018")` misparses day-first Indian/Pakistani/UK CSVs as Feb 9 while returning `Invalid Date` on `20/09/2018`. Column-level inference preserves 100% of valid dates.
3. **Currency Detection & Amount Sanitization:**
   - Auto-detects currency symbols (`$`, `Rs.`, `₹`, `€`, `£`) from column headers, cell text, or a dedicated `Currency` column (such as `INR` in `Daily Household Transactions.csv`).
   - Strips non-numeric characters via regex `/[^0-9.\-]+/g`, converts to positive `float64` magnitudes, and tracks whether a value was signed negative.
4. **Drop Unrecoverable Rows:** Any row with an unparseable/missing date or a null/zero amount is dropped and recorded in `invalid_rows_dropped` (`invalidDropped`).
5. **Two-Tier Category Standardization & Fuzzy Typo Repair:**
   - **Tier 1 (Exact Synonym Lookup):** Normalizes casing/whitespace (`"food "`, `"Food & Drink"`, `"Groceries"` → `"Food & Groceries"`).
   - **Tier 2 (Levenshtein Edit Distance DP):** Real Kaggle datasets like `budgetwise_synthetic_dirty.csv` contain 200+ misspelled labels (`Educaton`, `Utilties`, `Reent`, `Fod`, `Travl`, `Entertainmennt`). Our dynamic-programming Levenshtein distance solver computes minimum character insertions, deletions, and substitutions in $\mathcal{O}(m \cdot n)$ time against canonical targets:
     - Words with length $\le 4$: repaired if edit distance $\le 1$ (`Fod` → `Food & Groceries`, `Ren` → `Rent`).
     - Words with length $> 4$: repaired if edit distance $\le 2$ (`Educaton` → `Education`, `Utilties` → `Bills & Utilities`).
   - **Missing Category Imputation:** When `category` is blank/`NaN`, regex keyword matching over `description` infers the category (e.g., `"grocery|lunch|cafe"` → `Food & Groceries`) before falling back to `Other`.
6. **Chronological Sort & Audit Report:** Sorted ascending by `transaction_date`, producing an immutable `PreprocessingReport` dataclass (`initial_rows`, `duplicates_removed`, `invalid_rows_dropped`, `missing_categories_imputed`, `missing_payment_methods_imputed`, `formatted_amounts_fixed`, `categories_standardized`, `final_rows`).

---

## Step 4: Per-Category IQR Outlier Detection & Handling

**Files:** `src/outliers.py`, `scripts/benchmark_outliers.py`, and `applyOutlierWorkflow()` in `src/frontend/app_50.js`.

### 4.1 Why Global Outlier Detection Fails on Personal Finance
Running a single global IQR across all transactions compares a `$1,400` monthly `Rent` payment against `$6` `Coffee` purchases—falsely flagging legitimate rent or tuition payments as outliers. Grouping strictly by **`(transaction_type, category)`** ensures every transaction is judged only against peers in its own spending class.

### 4.2 Mathematical Formulation & Spread Floor
For every `(transaction_type, category)` group containing at least `min_group_size = 8` transactions:

$$\text{IQR} = \max\left(Q_3 - Q_1,\; 0.10 \times |\text{median}|\right)$$

$$\text{Lower Fence} = \max(0,\; Q_1 - k \cdot \text{IQR}), \qquad \text{Upper Fence} = Q_3 + k \cdot \text{IQR}$$

- **Minimum Group Size (`8`):** Groups with fewer than 8 records lack stable quartile estimates and are safely skipped (`groups_skipped`).
- **10% Median Spread Floor (`SPREAD_FLOOR = 0.10`):** In fixed-price categories like `Rent` where 9 out of 10 payments are identically `$1,000`, $Q_1 = Q_3 = 1000 \Rightarrow Q_3 - Q_1 = 0$. Without a spread floor, a normal `$1,050` rent adjustment would be flagged as an outlier! Flooring $\text{IQR}$ at $10\%$ of the median (`$100`) raises the upper fence to `$1,300` (`k=3`), eliminating false positives on fixed bills.
- **Why `k = 3.0` (Tukey's Far-Out Fence) Is Default over `k = 1.5`:** Personal spending is right-skewed. Running `python scripts/benchmark_outliers.py` empirically proved:
  - At `k = 1.5`: falsely flagged 1 valid transaction in `realistic_monthly_forecast_demo.csv`, degrading MAE from `$29.44` to `$68.41` (`+132.4%` worse).
  - At `k = 3.0`: **0 false positives** on both clean datasets while eliminating **95%–100%** of error on all three noisy Kaggle CSVs!

### 4.3 Handling Modes (`remove` vs. `cap` vs. `off`)
- **`remove` (default):** Drops flagged transactions prior to monthly aggregation. Best when extreme values represent corrupted entries or one-off non-recurring anomalies (e.g., synthetic billion-unit rows).
- **`cap` (Winsorization):** Keeps every row count intact but clips flagged amounts to `[lower_fence, upper_fence]`. Best when the user wants every transaction preserved without letting spikes dominate totals.
- **`off` (Keep All):** Runs detection and populates the audit tables/strip chart without altering any amounts.

### 4.4 Reproducing the Outlier Benchmark
```powershell
python scripts/benchmark_outliers.py --multiplier 3.0 --method remove
python scripts/benchmark_outliers.py --multiplier 3.0 --method cap
python scripts/benchmark_outliers.py --multiplier 1.5 --method remove
```

---

## Step 5: Monthly Aggregation & Exploratory Data Analysis (EDA)

**Files:** `src/preprocessing.py` (`calculate_monthly_totals`), `src/analysis.py`, and `computeAnalytics()` in `src/frontend/app_50.js`.

### 5.1 Monthly Aggregation Schema
Post-outlier transactions are grouped by `year_month` (`YYYY-MM`) and pivoted across `transaction_type` (`Income` / `Expense`):
- `remaining_balance = total_income - total_expense`
- `savings_rate_pct = (remaining_balance / total_income) * 100` (guarded by `total_income > 0`)
- `expense_mom_change_pct = total_expense.pct_change().fillna(0.0) * 100`
- `month_index = 1, 2, ..., N` (chronological integer feature for Linear Regression)

### 5.2 Adaptive Expenses-Only Support & Dynamic Budget Scaling
- **Expenses-Only Auto-Adaptation:** Many Kaggle expense trackers omit income rows entirely. When `incomeTxCount === 0`, ExpenseWise automatically swaps KPI Card 1 (`Total Income` → `Average Monthly Spend`) and KPI Card 3 (`Net Saved` → `Highest Spending Month`) and switches the Overview chart from grouped Income/Expense bars to Budget-Goal-aware Monthly Spending bars.
- **Order-of-Magnitude Slider Calibration (`calibrateBudgetSlider`):** Computes the uploaded CSV's average monthly spend $\bar{e}$, derives a clean step size from $10^{\lfloor\log_{10}(\bar{e})\rfloor - 2}$, and sets `min = 0.4 × avg`, `max = 1.9 × avg`, `default = 1.0 × avg`. Thus a `$2,500/mo` USD CSV and a `₹95,000/mo` INR CSV both get smooth, proportional budget sliders automatically.
- **Zero-Truncation KPI Formatting (`format_pkr_compact` / `fmtCompact`):** Values $\ge 10^6$ display compactly (`$1.23M`) with the exact figure (`Exact: $1,227,194`) rendered directly beneath in `JetBrains Mono` (`tabular-nums`).

---

## Step 6: Predictive Modeling — Linear Regression & Holdout MAE

**Files:** `src/prediction.py` (`scikit-learn`) and `computeAnalytics()` in `src/frontend/app_50.js` (matching OLS engine).

### 6.1 Closed-Form Ordinary Least Squares (OLS)
Given chronological monthly expenditure pairs $\{(t, y_t)\}_{t=1}^{N}$:

$$\beta_1 = \frac{N \sum t y_t - (\sum t)(\sum y_t)}{N \sum t^2 - (\sum t)^2}, \qquad \beta_0 = \bar{y} - \beta_1 \bar{t}, \qquad \hat{y}_t = \max(0,\; \beta_0 + \beta_1 t)$$

### 6.2 Chronological 80/20 Holdout Evaluation (No Temporal Leakage)
1. **When $N \ge 5$ months:** Reserve the final $k = \max(2, \text{round}(0.20 \cdot N))$ months as an **unseen holdout test set**. Fit OLS strictly on the earliest $N - k$ training months, predict the $k$ holdout months, and compute:
   $$\text{MAE}_{\text{test}} = \frac{1}{k} \sum_{i=N-k+1}^{N} |y_i - \hat{y}_i|$$
2. **When $3 \le N < 5$ months:** Compute in-sample full-series MAE (`test_mae = None`).
3. **Final Refit for Forward Forecasting:** Refit OLS on **all $N$ historical months** so the most recent spending signal informs future months $N+1, \dots, N+H$ ($H \in [1, 6]$).
4. **Expected Range Band:** Construct symmetric budgeting bounds around every forecasted month:
   $$\text{Lower}_h = \max(0,\; \hat{y}_{N+h} - \text{MAE}), \qquad \text{Upper}_h = \hat{y}_{N+h} + \text{MAE}$$

### 6.3 Interpreting `R²` vs. `MAE` on Different Datasets
- **Trending series (`realistic_monthly_forecast_demo.csv`):** Spending climbs steadily by `+$61.25/mo` → **`R² = 0.9828`**, Holdout MAE **`$29.44`** (`< 1%` error).
- **Stationary noisy series (`Personal_Finance_Dataset.csv`):** Spending oscillates around a flat mean (`slope = +$3.95/mo`) → **`R² ≈ 0.000`** is mathematically expected because a horizontal trend equals the sample mean, while Holdout MAE (**`$4,593.94`**) honestly quantifies typical month-to-month fluctuation.

---

## Step 7: Frontend Architecture, 3D SVG Logo & Multi-Page Delivery

**Files:** `app.py`, `src/frontend/builder.py`, `src/frontend/template_50.html`, `src/frontend/styles_50.css`, `src/frontend/app_50.js`, `assets/expensewise_logo.svg`.

### 7.1 Full-Viewport Streamlit Embedding & Cache Invalidation
`app.py` hides default Streamlit chrome (`stHeader`, `stToolbar`, `stFooter`) and mounts the compiled HTML bundle via `st.iframe(compiled_html, width="stretch", height=960)` pinned to `position: fixed; inset: 0; width: 100vw; height: 100vh;`. The `@st.cache_data` wrapper keys on `(LOGO_PATH.mtime, CSS_PATH.mtime, HTML_PATH.mtime, JS_PATH.mtime)` so any edit to CSS, HTML, JS, or the SVG logo immediately invalidates the cache on reload.

### 7.2 Standalone Isometric 3D SVG Logo (`assets/expensewise_logo.svg`)
- Pure geometric `<polygon>` facets in `30°` isometric projection (`dx = 46`, `dy = 26.6`) with zero `<text>` tags: back apex prism in Safety Orange (`#FF5A1F`), flanking prisms in Midnight Navy (`#020930`), and front step in Moon White (`#FFFFFF` / `#EAECEF`).
- **Critical Browser Rendering Fix:** Embedding the same inline `<svg>` twice in one HTML document duplicates `<defs>` IDs (`ewOrangeTop`, `ewAmbientShadow`). When `#uploadGate` receives `display: none`, Chromium drops `url(#...)` fills on the second SVG inside the dashboard header. `builder.py` solves this cleanly by encoding `expensewise_logo.svg` as an isolated `data:image/svg+xml;base64,...` `<img>` tag, giving every instance an independent SVG document scope.

### 7.3 7-Page State Machine (`app_50.js`)
A single `STATE` object drives all seven pages (`overview`, `categories`, `forecast`, `cleanup`, `outliers`, `transactions`, `team`):
- Any change to `outlierMethod`, `outlierMultiplier`, `selectedPeriod`, `selectedCategories`, `forecastHorizon`, `currency`, or adding a new transaction calls `applyOutlierWorkflow()` → `refreshDashboard()`, re-rendering all SVG charts and tables in `< 15 ms` with zero server round-trips.
- `downloadCleanedCsv()` serializes `STATE.computed.filtered` (post-cleanup, post-outlier-handling) using RFC-4180 quote escaping so exported CSVs open cleanly in Excel, Pandas, or Tableau.

---

## Step 8: Verification, Testing, PDF Export & GitHub Workflow

### 8.1 Full Automated Verification Suite
```powershell
# 1. Verify JavaScript syntax (Node.js)
node -c src/frontend/app_50.js

# 2. Run all 11 Python unit & integration tests
python -m pytest -v

# 3. Verify Streamlit headless AppTest boot
python -c "from streamlit.testing.v1 import AppTest; at = AppTest.from_file('app.py'); at.run(); assert not at.exception"

# 4. Run empirical outlier benchmarks across all 5 CSVs
python scripts/benchmark_outliers.py --multiplier 3.0 --method remove
```

### 8.2 Regenerating Styled PDFs (`scripts/export_docs_pdf.py`)
Whenever any Markdown file in `docs/` is updated, regenerate all styled A4 PDFs (with full-bleed Midnight Navy cover pages and Unicode math rendering) via headless Microsoft Edge:

```powershell
python scripts/export_docs_pdf.py
```

### 8.3 Git & GitHub Sync
```powershell
git status
git add -A
git commit -m "Describe your technical update"
git push origin main
```

---

## Step 9: Engineering Extension Playbook

To extend ExpenseWise beyond its current release, follow these clean architectural hooks:

1. **Seasonal / Non-Linear Forecasting:** Add a `model_type="seasonal"` branch in `src/prediction.py` that constructs 11 one-hot calendar-month dummy columns alongside `month_index` (or wraps `statsmodels` SARIMA / `prophet`), keeping the exact same `PredictionResult` dataclass contract so the UI and tests require zero breaking changes.
2. **Per-Category Expenditure Forecasting:** Loop `train_and_predict_expenditure()` over each category's monthly pivot column in `src/analysis.py` to project next month's `Food`, `Rent`, and `Utilities` individually.
3. **Cloud Deployment (Streamlit Community Cloud):** Push to `https://github.com/argentium0/ExpenseWise`, connect the repo at `share.streamlit.io`, set main file path to `app.py` (Python 3.12/3.13), and deploy with zero extra configuration because `.streamlit/config.toml` and `requirements.txt` are already production-ready.
