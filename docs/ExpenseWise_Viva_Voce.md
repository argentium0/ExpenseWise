# ExpenseWise — Complete Technical Viva Voce Guide

**Subject:** Data Science Fundamentals | **Instructor:** Dr. Fiaz Gul  
**Team:** Muhammad Abdullah (`FA23-BCS-051`) · Abdul Ahad (`FA23-BCS-005`) · Abdur Rehman Jadoon (`FA23-BCS-006`)

---

## Part A: Project Motivation, Scope & Data Science Fundamentals

### Q1. What problem does ExpenseWise solve, and why is it a Data Science project rather than just a simple CRUD tracker?
**Answer:** A basic CRUD tracker only stores and displays raw rows. ExpenseWise implements the complete Data Science lifecycle: (1) ingesting heterogeneous, dirty real-world CSV datasets, (2) automated data wrangling (deduplication, date/currency normalization, missing-value imputation, and Levenshtein fuzzy typo repair), (3) statistical aggregation and exploratory data analysis (monthly trends, savings ratios, category distributions), and (4) supervised machine learning (Linear Regression) evaluated with chronological holdout Mean Absolute Error (MAE) to forecast future monthly expenditure.

### Q2. Why did you require user CSV upload (Kaggle datasets) instead of hardcoding a sample dataset or connecting to live bank APIs?
**Answer:** Requiring CSV upload makes the application genuinely general-purpose—any real-world Kaggle dataset or personal export works immediately—without inflating the presentation with synthetic-only results. Avoiding live bank APIs keeps user financial credentials private and ensures the project remains reproducible and self-contained.

### Q3. What are the core stages of your data pipeline?
**Answer:** Five sequential stages:
1. **Ingestion & Schema Normalization** (RFC-4180 CSV parsing + header alias detection / fallback column matcher).
2. **Data Cleaning & Standardization** (deduplication, date/amount parsing, missing value handling, fuzzy category repair).
3. **Aggregation & Feature Engineering** (grouping into chronological `YYYY-MM` monthly totals and integer `month_index` $t = 1, \dots, N$).
4. **Exploratory Visualization** (interactive monthly bar/line charts, ranked category bars, proportional donut chart).
5. **Predictive Modeling & Evaluation** (OLS Linear Regression trained on monthly totals, evaluated via 80/20 chronological holdout MAE).

---

## Part B: Data Ingestion, Preprocessing & Fuzzy Typo Repair

### Q4. How does ExpenseWise handle different Kaggle CSVs that have different column names?
**Answer:** Both `src/data_loader.py` and `src/frontend/app_50.js` normalize headers to lowercase and match against curated alias dictionaries (e.g., `Date` / `transaction_date` / `datetime`; `Amount` / `Value` / `Debit` & `Credit`; `Category` / `Subcategory`; `Type` / `Income/Expense`; `Mode` / `payment_method`). If an uploaded CSV uses completely unfamiliar column names, an interactive **Match Your CSV Columns** screen appears automatically so the user can map columns in two clicks.

### Q5. How do you handle `DD/MM/YYYY` vs. `MM/DD/YYYY` date ambiguity in Kaggle CSVs?
**Answer:** Before parsing individual rows, `detectDayFirst()` scans up to 250 sample dates in the CSV and counts how often the first numeric token exceeds 12 versus the second token. If first-token values $> 12$ dominate (e.g., `20/09/2018` in `Daily Household Transactions.csv`), the entire column is parsed day-first; otherwise month-first. ISO dates (`YYYY-MM-DD`) and text dates (`December 22 2021`) are also handled explicitly.

### Q6. Why can't you just split a CSV row on `","`?
**Answer:** Real-world CSV fields frequently contain commas inside quotes, such as `"$1,450.50"` or `"Groceries, vegetables"`. Naive `.split(",")` breaks column alignment. We implemented a proper RFC-4180 state-machine tokenizer (`parseCsvGrid`) that tracks quote state, handles escaped quotes (`""`), strips UTF-8 BOMs, and auto-detects `,`, `;`, or `\t` delimiters.

### Q7. How did you handle the 200+ misspelled categories in `budgetwise_synthetic_dirty.csv` (like `Educaton`, `Utilties`, `Reent`, `Fod`)?
**Answer:** After exact alias dictionary lookup, we apply **Levenshtein edit distance** (`editDistance(a, b)`) against canonical category names (`food`, `rent`, `travel`, `utilities`, `education`, `entertainment`, `health`, `shopping`, `transport`, `savings`, `other`). If the edit distance is $\le 1$ for short words ($\le 4$ characters) or $\le 2$ for longer words, the typo is automatically mapped to its canonical category and logged in the cleanup audit count.

### Q8. What happens to missing values and duplicate rows?
**Answer:**
- **Exact duplicates:** Removed via deduplication before aggregation so totals aren't double-counted (e.g., 829 duplicates removed in `budgetwise_synthetic_dirty.csv`, 62 in `Daily Household Transactions.csv`).
- **Unrecoverable rows:** Rows missing a valid date or having a null/zero amount are dropped and counted under *Incomplete Skipped*.
- **Recoverable missing values:** Missing categories are inferred using keyword rules on the transaction description (e.g., `"grocery"` $\rightarrow$ `Food & Groceries`), and missing payment methods default to `Unspecified` / `Cash`.

### Q9. What happens if someone uploads an Expenses-Only CSV with no Income rows?
**Answer:** The pipeline detects `hasIncome === false` automatically and adapts the Overview KPI cards from *Total Income / Net Saved* to *Average Monthly Spend / Highest Spending Month* so the user never sees misleading negative savings rates.

---

## Part C: Exploratory Data Analysis & UI/UX Engineering

### Q10. Why did you split the dashboard into 6 separate pages instead of one long scrolling page?
**Answer:** Putting KPIs, category breakdowns, ML forecasting, data cleanup audits, and transaction tables on a single long scroll creates cognitive overload. Separating them into dedicated pages (**Overview → Categories → Forecast → Data Cleanup → Transactions → Team**) gives each analytical task focused screen space while preserving shared filters and state.

### Q11. How did you prevent large currency figures from truncating (`Rs. 1,605,...`) on KPI cards?
**Answer:** We built a compact currency formatter (`format_pkr_compact` / `fmtCompact`) that displays figures $\ge 10^6$ in compact form (e.g., `$1.23M`) while placing the exact full figure (`Exact: $1,227,194`) directly underneath in monospace tabular numerals (`font-variant-numeric: tabular-nums`).

### Q12. How do you ensure the Monthly Budget Goal slider works for both USD (`$2,000/mo`) and PKR/INR (`₹100,000/mo`) CSVs?
**Answer:** Instead of hardcoding a fixed range, `calibrateBudgetSlider()` computes the uploaded dataset's actual average monthly expenditure and dynamically scales the slider's `min` ($0.4\times$), `max` ($1.9\times$), `default` ($1.0\times$), and step size to the dataset's exact order of magnitude.

---

## Part D: Linear Regression, Holdout Split & Evaluation Metrics

### Q13. Explain the exact mathematical model used for monthly expenditure prediction.
**Answer:** We use **Simple Linear Regression** via Ordinary Least Squares (OLS):
$$\hat{y}_t = \beta_0 + \beta_1 t$$
where $t = 1, 2, \dots, N$ is the chronological month index, $\beta_1 = \frac{N\sum t y_t - (\sum t)(\sum y_t)}{N\sum t^2 - (\sum t)^2}$ is the monthly trend slope, and $\beta_0 = \bar{y} - \beta_1 \bar{t}$ is the intercept. Negative predictions are clipped at `0` because expenditure cannot be negative.

### Q14. Why do you use a *chronological* 80/20 train-test split instead of random `train_test_split(..., shuffle=True)`?
**Answer:** Monthly expenditure is a **time series**. Random shuffling allows the model to train on future months (e.g., December 2024) and predict past months (e.g., March 2024), causing **temporal data leakage** and artificially optimistic error scores. A chronological split trains strictly on the earliest 80% of months and evaluates on the unseen most recent 20% of months—mirroring real-world forecasting.

### Q15. Why did you choose Mean Absolute Error (MAE) instead of MSE or RMSE?
**Answer:**
1. **Direct Interpretability:** MAE is in the exact same currency units as the user's spending (e.g., `±$4,594`), whereas MSE is in squared currency units (`$^2`).
2. **Robustness to Outliers:** Because MAE averages $|y_i - \hat{y}_i|$ linearly rather than squaring errors, a single unusually expensive month (e.g., buying a laptop or paying semester tuition) does not distort the error metric as severely as RMSE.
3. **Practical Budgeting Band:** `Predicted ± MAE` directly gives the user a realistic expected low–high spending range for upcoming months.

### Q16. On `Personal_Finance_Dataset.csv`, why is $R^2 \approx 0.000$ even though Holdout MAE is a reasonable `$4,594`?
**Answer:** $R^2$ measures how much variance is explained by a linear slope relative to the flat mean ($\bar{y}$). In `Personal_Finance_Dataset.csv`, monthly spending fluctuates steadily around `~$20,450` across all 60 months with almost zero upward or downward drift (`slope = +$3.95/month`). When the true underlying process is stationary (flat mean + noise), the optimal linear fit has $\beta_1 \approx 0$, so $R^2 \approx 0$ is **mathematically expected**—and MAE (`$4,594`) accurately reflects the true month-to-month prediction error.

### Q17. How does ExpenseWise detect and handle extreme outliers (such as the billion-unit spikes in `budgetwise_finance_dataset.csv`)?
**Answer:** ExpenseWise runs a dedicated **per-category Interquartile Range (IQR)** stage (`src/outliers.py` and **Page 5: Outliers**) between data cleanup and monthly aggregation. Grouping by `(transaction_type, category)` prevents legitimate high-ticket categories (like `Rent`) from being flagged against small purchases (like `Food`). On `budgetwise_finance_dataset.csv`, `3× IQR` removal flags 706 extreme rows (4.97%) and slashes chronological holdout MAE from **`1.07 billion` down to `79,583` (-100.0%)**, while on `budgetwise_synthetic_dirty.csv` MAE drops from **`718,665` to `7,131` (-99.0%)**.

### Q17b. Why did you choose `3× IQR` (Tukey's far-out fence) as the default instead of `1.5× IQR`, and what is the Spread Floor?
**Answer:** Personal finance amounts are naturally right-skewed. In our empirical benchmark (`scripts/benchmark_outliers.py`), `1.5× IQR` falsely flagged a normal transaction in `realistic_monthly_forecast_demo.csv` (worsening MAE from `$29.44` to `$68.41`), whereas `3× IQR` produced **0% false positives** on both clean datasets while still removing 95%–100% of error on noisy Kaggle CSVs. We also enforce a **10% median spread floor** (`IQR = max(Q3 − Q1, 0.10 × |median|)`) so fixed-price categories where `Q1 == Q3` (`IQR = 0`, like identical monthly rent) don't flag a small normal rent increase. Users can still toggle between `3× IQR` / `1.5× IQR` and `Remove` / `Cap at Limit` / `Keep All` live on Page 5.

### Q18. Why do you refit the model on 100% of historical months *after* computing holdout MAE?
**Answer:** Holdout splitting is solely for estimating out-of-sample generalization error. Once MAE is measured, discarding the most recent 20% of months when predicting *next* month would throw away the freshest spending signal. Refitting on all $N$ months produces the best possible forward projection while keeping the honest holdout MAE as the error band.

---

## Part E: Architecture, Testing & Edge Cases

### Q19. What happens if a user uploads a CSV with only 1 month of data?
**Answer:** Linear Regression requires at least 2–3 distinct monthly periods to fit a line. ExpenseWise handles this gracefully—in `src/prediction.py` it raises a descriptive `ValueError`, and in the UI it still displays Overview, Categories, Cleanup, and Transactions while showing a friendly message on the Forecast page (*"At least 2 months of spending history are needed to project future months"*).

### Q20. How is the codebase tested?
**Answer:** We maintain 9 automated `pytest` tests in `tests/test_pipeline.py` verifying CSV schema normalization, category/payment standardization, compact currency formatting, full preprocessing counts, EDA summaries and Plotly figures, Linear Regression training + MAE validation, edge-case rejection (`< 3` months), standalone 3D SVG logo validity, and multi-page bundle integrity.

---

## Part F: Role-Specific Viva Questions & 2-Minute Live Demo Script

### For Muhammad Abdullah (`FA23-BCS-051` — Forecasting & ML Modeling)
- **Expect questions on:** OLS formula derivation ($\beta_0, \beta_1$), why chronological split beats random split, MAE vs. RMSE vs. $R^2$, why $R^2 \approx 0$ on stationary data, and how the `±MAE` confidence cone is constructed in `src/prediction.py`.
- **Key code to know:** `train_and_predict_expenditure()` in `src/prediction.py` and `computeAnalytics()` in `src/frontend/app_50.js`.

### For Abdul Ahad (`FA23-BCS-005` — EDA, Visualizations & Multi-Page UX)
- **Expect questions on:** How monthly summaries and category shares are computed, why bar + donut + line charts were selected for different analytical questions, how KPI truncation is prevented, and how adaptive Expenses-Only vs. Income+Expense views work.
- **Key code to know:** `src/analysis.py`, `assets/expensewise_logo.svg`, `src/frontend/template_50.html`, and `src/frontend/styles_50.css`.

### For Abdur Rehman Jadoon (`FA23-BCS-006` — CSV Ingestion, Preprocessing & Fuzzy Cleaning)
- **Expect questions on:** RFC-4180 CSV parsing for quoted commas, `DD/MM/YYYY` vs. `MM/DD/YYYY` auto-detection, exact vs. post-normalization deduplication, Levenshtein edit distance for category typo repair, and currency auto-detection.
- **Key code to know:** `src/data_loader.py`, `src/preprocessing.py`, `src/categorization.py`, and `parseCsvGrid()` / `tidyCategory()` in `src/frontend/app_50.js`.

### Recommended 2-Minute Live Demo Flow
1. **Launch** `python -m streamlit run app.py` — show the clean Upload Screen and standalone 3D symbol logo.
2. **Upload `budgetwise_synthetic_dirty.csv`** — immediately jump to **Page 4 (Data Cleanup)** to prove 800+ duplicates and 10,000+ category typos were automatically cleaned.
3. **Walk Pages 1 → 2 → 3** — show Monthly Bars vs. Trend Line + Budget Goal slider (**Overview**), click a category bar to open the breakdown modal (**Categories**), and adjust the `1–6 Months` slider to show live Linear Regression forecast updates (**Forecast**).
4. **Live Entry & Export (Page 5)** — click **+ Add Entry**, add a transaction, show charts updating instantly, and click **Download Cleaned CSV**.
