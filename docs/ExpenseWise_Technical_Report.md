# ExpenseWise: Personal Expense Analysis and Monthly Expenditure Prediction

**Technical Project Report**

| Field | Details |
| :--- | :--- |
| **Course / Subject** | Data Science Fundamentals |
| **Instructor** | Dr. Fiaz Gul |
| **Institution** | COMSATS University Islamabad, Abbottabad Campus |
| **Team Members** | **Muhammad Abdullah** (`FA23-BCS-051`)<br>**Abdul Ahad** (`FA23-BCS-005`)<br>**Abdur Rehman Jadoon** (`FA23-BCS-006`) |
| **Repository** | `https://github.com/argentium0/ExpenseWise` |
| **Submission Date** | December 2026 |

---

## Abstract

Managing personal finances effectively requires structured record-keeping, consistent categorization, and forward-looking expenditure awareness. Raw transaction logs exported from banking portals or public personal finance repositories frequently suffer from missing values, duplicate entries, heterogeneous date formats, currency-string noise, and inconsistent category spellings. **ExpenseWise** is an end-to-end data science application designed to ingest arbitrary personal finance CSV datasets, execute an automated multi-stage preprocessing and fuzzy category-standardization pipeline, present interactive exploratory visualizations across dedicated multi-page views, and forecast upcoming monthly expenditure using Ordinary Least Squares (OLS) **Linear Regression** evaluated via chronological holdout **Mean Absolute Error (MAE)**. Evaluated across four real-world Kaggle datasets totaling **35,697 raw transactions** (spanning 45 to 60 monthly periods), ExpenseWise removes up to **900 exact duplicates** and standardizes over **13,000 noisy category records** per dataset while delivering sub-second interactive forecasting and one-click cleaned CSV export.

---

## 1. Introduction

Personal financial literacy is a critical challenge for students and working individuals alike. Although digital payments, mobile wallets, and banking statements generate abundant transactional data, raw ledgers rarely provide actionable insight on their own. Without structured aggregation and trend analysis, individuals struggle to quantify their true monthly burn rate, detect category-level spending drift, or estimate upcoming financial obligations.

**ExpenseWise** bridges this gap by applying core Data Science Fundamentals—data acquisition, cleaning, transformation, exploratory data analysis (EDA), statistical visualization, and supervised regression modeling—inside a clean, accessible multi-page web application. Rather than relying on hardcoded sample data or connecting to sensitive live bank APIs, ExpenseWise adopts a **bring-your-own-CSV** architecture compatible with public Kaggle personal finance datasets and personal tracker exports.

---

## 2. Problem Statement

Individuals attempting to analyze historical expense records face four recurring technical barriers:

1. **Schema Heterogeneity:** Real-world CSV exports use inconsistent column names (e.g., `Date` vs. `transaction_date`, `Mode` vs. `payment_method`, `Income/Expense` vs. `Type`).
2. **Data Quality Degradation:** Transaction logs routinely include exact duplicate rows, missing categories, blank payment channels, mixed `DD/MM/YYYY` and `MM/DD/YYYY` date formats, currency symbols (`$`, `₹`, `Rs.`), and misspelled category labels (e.g., `Educaton`, `Utilties`, `Reent`, `Fod`).
3. **Fragmented Financial Visibility:** Raw line-item tables obscure macro trends such as monthly savings rates, peak spending categories, and month-over-month expenditure volatility.
4. **Lack of Forward Budget Visibility:** Descriptive summaries explain past spending but do not provide a quantitative estimate of next month's expected expenditure or a realistic margin of error.

---

## 3. Project Objectives and Scope

### 3.1 Core Objectives
- Ingest user-uploaded personal finance CSV files with automatic column detection and an interactive fallback column mapper.
- Clean and standardize raw records by removing duplicates, dropping unrecoverable null/zero entries, parsing mixed date and currency formats, and repairing category typos.
- Aggregate cleaned records into chronological monthly totals (`total_income`, `total_expense`, `remaining_balance`, `savings_rate_pct`).
- Deliver clear exploratory visualizations (monthly bar/line charts, ranked horizontal category bars, and proportional category share donuts) across separate, uncluttered pages.
- Train and evaluate a Linear Regression model (`scikit-learn` / OLS) to forecast future monthly expenditure (`1–6 months` ahead) using chronological holdout **Mean Absolute Error (MAE)**.
- Provide one-click export of the cleaned, structured CSV dataset.

### 3.2 Scope Boundaries
ExpenseWise operates exclusively on user-supplied CSV files processed locally in-session; it intentionally excludes live bank API integrations, authentication servers, and multi-currency exchange-rate feeds to remain practical, privacy-preserving, and reproducible.

---

## 4. System Architecture and Technology Stack

ExpenseWise is architected into a modular Python data science backend (`src/`) paired with a full-viewport, multi-page interactive frontend rendered via Streamlit (`st.iframe`).

```text
User Kaggle CSV Upload
        │
        ▼
[1. Data Ingestion & Schema Normalization]  ──► src/data_loader.py & RFC-4180 CSV Parser
        │
        ▼
[2. Data Preprocessing & Fuzzy Cleaning]    ──► src/preprocessing.py & src/categorization.py
        │
        ▼
[3. Monthly & Category Aggregation (EDA)]   ──► src/analysis.py (KPIs, Bar/Donut/Line Visuals)
        │
        ▼
[4. Linear Regression & Holdout MAE Engine] ──► src/prediction.py (OLS Fit + 1–6M Forecast)
        │
        ▼
[5. Multi-Page Web Application (Streamlit)] ──► app.py + src/frontend/ + assets/expensewise_logo.svg
```

### Technology Stack

| Layer | Technology | Role in System |
| :--- | :--- | :--- |
| **Core Language** | Python 3.13 | Backend data pipeline, ML modeling, and application runtime |
| **Data Engineering** | Pandas `2.3.3`, NumPy `2.3.5` | DataFrame ingestion, cleaning, grouping, and numerical arrays |
| **Machine Learning** | Scikit-learn `1.10.0` | `LinearRegression` model training and `mean_absolute_error` evaluation |
| **Visualization** | Plotly `7.2.0` & Interactive SVG | Interactive charts with hover tooltips, trend lines, and MAE cones |
| **Web Delivery** | Streamlit `1.68.0` | Local server hosting and full-viewport web app embedding (`st.iframe`) |
| **Quality Assurance** | Pytest `9.2.0` | Automated unit & integration tests verifying every pipeline module |
| **Brand Identity** | Standalone 3D SVG | Custom isometric 3D geometric symbol (`assets/expensewise_logo.svg`) |

---

## 5. Data Collection and Datasets Evaluated

Four real-world personal finance CSV datasets from Kaggle were acquired into `datasets/` to validate ExpenseWise across clean, moderately messy, and heavily corrupted real-world schemas:

| Dataset File | Kaggle Source | Raw Rows | Time Span | Key Schema Columns |
| :--- | :--- | :---: | :---: | :--- |
| `Personal_Finance_Dataset.csv` | `ramyapintchy/personal-finance-data` | 1,500 | 60 mos (2020–2024) | `Date`, `Transaction Description`, `Category`, `Amount`, `Type` |
| `Daily Household Transactions.csv` | `prasad22/daily-transactions-dataset` | 2,461 | 45 mos (2015–2018) | `Date`, `Mode`, `Category`, `Subcategory`, `Note`, `Amount`, `Income/Expense`, `Currency` |
| `budgetwise_finance_dataset.csv` | `mohammedarfathr/budgetwise-personal-finance-dataset` | 15,900 | 48 mos (2021–2024) | `transaction_id`, `user_id`, `date`, `transaction_type`, `category`, `amount`, `payment_mode`, `location`, `notes` |
| `budgetwise_synthetic_dirty.csv` | `mohammedarfathr/budgetwise-personal-finance-dataset` | 15,836 | 48 mos (2019–2022) | Same 9 columns with intentional typos, `$` strings, text dates, and duplicates |

---

## 6. Data Preprocessing and Fuzzy Category Standardization

Every uploaded CSV passes through a deterministic 6-step preprocessing pipeline:

1. **RFC-4180 Tokenization & Schema Normalization:** Correctly handles quoted fields containing commas (`"$1,450.00"`), UTF-8 BOM headers, and delimiter variations (`,`, `;`, `\t`). Common header aliases are mapped automatically; unrecognized schemas trigger an interactive column-matching helper.
2. **Duplicate Elimination:** Exact duplicate rows are removed before aggregation so spending metrics are never inflated.
3. **Column-Aware Date Normalization:** Scans date samples to distinguish `DD/MM/YYYY` (common in South Asian and European CSVs) from `MM/DD/YYYY` (US CSVs) and ISO-8601 (`YYYY-MM-DD`) or natural-language dates (`December 22 2021`), converting all valid dates to canonical `YYYY-MM-DD` and `YYYY-MM` period keys.
4. **Currency & Amount Sanitization:** Strips currency prefixes (`$`, `₹`, `Rs.`, `€`, `£`), thousands separators, and whitespace; coerces values to positive floating-point magnitudes; auto-detects currency symbols from headers, cell text, or a dedicated `Currency` column.
5. **Missing-Value Handling & Fuzzy Typo Repair:** Unrecoverable rows with null/unparseable dates or zero/null amounts are dropped. Missing categories are inferred via description keyword matching, and misspelled categories (such as `Educaton`, `Utilties`, `Rentt`, `Fod`, `Travl`) are repaired using **Levenshtein edit distance** ($\le 1$ edit for short words $\le 4$ chars; $\le 2$ edits for longer words) against canonical category targets.
6. **Chronological Monthly Aggregation:** Records are sorted chronologically and aggregated into monthly income, monthly expenditure, remaining balance, and month-over-month percentage change.

---

## 7. Exploratory Data Analysis (EDA) and Multi-Page Design

To avoid information overload and make financial insights accessible to non-technical users, ExpenseWise separates each stage of the workflow onto its own dedicated page:

- **Page 1 — Overview:** Displays four adaptive KPI cards (automatically switching from *Total Income / Net Saved* to *Average Monthly Spend / Highest Month* if an expenses-only CSV is uploaded), a customizable Monthly Budget Goal slider, and an interactive Monthly Income vs. Spending chart (`Monthly Bars` / `Trend Line`).
- **Page 2 — Categories:** Ranks expense categories via horizontal bars, renders a proportional Donut chart, provides click-to-inspect category detail popups, and auto-generates three plain-English spending takeaways directly from the uploaded data.
- **Page 3 — Spending Forecast:** Presents the Linear Regression forecast chart (`1–6 months` ahead) with shaded `±MAE` expected-range cone, upcoming monthly estimate table, and a plain-English reliability explanation.
- **Page 4 — Data Cleanup:** Audits the exact preprocessing impact (original rows, duplicates removed, incomplete rows skipped, categories standardized, clean rows ready) with a cleaned-sample preview and CSV export.
- **Page 5 — Transactions:** Provides full-text search, `All / Expenses / Income` filtering, a slide-over `+ Add Entry` drawer that updates all charts and refits the model live, and cleaned CSV download.
- **Page 6 — Team:** Credits the three contributors and their respective architectural domains.

---

## 8. Predictive Modeling: Linear Regression and MAE Evaluation

### 8.1 Model Formulation
Monthly expenditure is modeled as a linear function of chronological month index $t \in \{1, 2, \dots, N\}$:

$$\hat{y}_t = \beta_0 + \beta_1 t$$

where:
- $\hat{y}_t$ is the estimated total expenditure for month $t$,
- $\beta_0$ is the baseline expenditure intercept, and
- $\beta_1$ is the average monthly spending slope (change in expenditure per month).

The parameters $(\beta_0, \beta_1)$ are estimated via Ordinary Least Squares (OLS) minimizing squared residuals $\sum_{t=1}^{N}(y_t - \hat{y}_t)^2$.

### 8.2 Chronological Holdout Evaluation and MAE
Random train/test shuffling leaks future temporal information in time-series data. ExpenseWise therefore enforces a **chronological 80% / 20% train-test split** (when $N \ge 5$ months): the model is trained strictly on the earliest 80% of months and evaluated on the unseen final 20% holdout months using **Mean Absolute Error (MAE)**:

$$\text{MAE} = \frac{1}{k} \sum_{i=1}^{k} \left| y_i - \hat{y}_i \right|$$

MAE is chosen as the primary evaluation metric because it is expressed directly in the user's currency units (e.g., `±$4,594`), making it immediately interpretable as a practical budgeting buffer (`[Predicted − MAE, Predicted + MAE]`). After holdout evaluation, the model is refit on all $N$ historical months to project future months $N+1, \dots, N+H$ ($H \in \{1, \dots, 6\}$).

---

## 9. Empirical Evaluation Results

Table 9.1 summarizes live execution of the ExpenseWise Python pipeline across all four downloaded Kaggle CSV datasets:

| Dataset | Raw Rows | Duplicates Removed | Invalid Dropped | Categories Standardized | Clean Rows | Months | Next-Month Forecast | Holdout Test MAE | Full-Series MAE |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Personal_Finance_Dataset.csv` | 1,500 | 0 | 0 | 1,350 | 1,500 | 60 | `$20,573.81` | `$4,593.94` | `$4,190.29` |
| `Daily Household Transactions.csv` | 2,461 | 62 | 0 | 1,439 | 2,399 | 45 | `₹141,936.60` | `₹127,261.23` | `₹52,974.57` |
| `budgetwise_synthetic_dirty.csv` | 15,836 | 829 | 492 | 10,623 | 14,515 | 48 | `887,031.96` | `718,664.89` | `673,904.77` |
| `budgetwise_finance_dataset.csv` | 15,900 | 900 | 805 | 13,170 | 14,195 | 48 | `1,409,396,264.77`* | `1,066,379,857.63`* | `1,210,603,623.76`* |

### Key Analytical Observations
1. **Preprocessing Impact:** On `budgetwise_synthetic_dirty.csv` and `budgetwise_finance_dataset.csv`, the pipeline automatically eliminated **829–900 duplicate rows**, dropped **492–805 malformed records**, and repaired **10,623–13,170 inconsistent category labels**.
2. **Baseline Accuracy on Clean Personal Ledgers:** On `Personal_Finance_Dataset.csv` (60 months), OLS Linear Regression achieved a stable holdout MAE of **`$4,593.94`** against average monthly expenses near `$20,453`, demonstrating reliable baseline budget estimation.
3. **Outlier Sensitivity Finding:** `budgetwise_finance_dataset.csv` contains intentional synthetic extreme-value anomalies (single-month spikes exceeding `6.0 × 10⁹`). Because OLS minimizes squared error, extreme outliers pull both the regression line and MAE upward—directly illustrating why IQR/Z-score outlier winsorization or robust regression (Huber / Quantile Regression) is a high-value future enhancement.

---

## 10. Software Verification and Automated Testing

An automated `pytest` suite (`tests/test_pipeline.py`) validates nine critical behaviors on every code change:
1. Standalone 3D SVG logo integrity (valid XML, pure geometric `<polygon>` facets, zero `<text>` tags, strict brand palette).
2. Upload-first multi-page application bundle verification (all 6 pages mounted, 3 team members present, zero preloaded sample data).
3. Flexible Kaggle CSV header normalization (`Date`, `Subcategory`, `Value`, `Income/Expense`, `Mode`).
4. Category alias and payment-method standardization.
5. Compact currency formatting preventing KPI truncation (`Rs. 1.61M` + exact sub-label).
6. End-to-end preprocessing audit counts (duplicates, nulls, formats, and monthly totals).
7. EDA summary calculations and interactive Plotly chart generation.
8. Linear Regression model training, chronological holdout MAE computation, and forecast cone rendering.
9. Defensive validation rejecting insufficient historical series (`< 3` months).

All **9 / 9 automated tests pass** cleanly (`python -m pytest -v`).

---

## 11. Team Contributions

| Team Member | Registration No. | Primary Responsibilities |
| :--- | :---: | :--- |
| **Muhammad Abdullah** | `FA23-BCS-051` | Linear Regression predictive modeling (`src/prediction.py`), chronological 80/20 holdout MAE evaluation, forecast confidence-cone visualization, and statistical verification. |
| **Abdul Ahad** | `FA23-BCS-005` | Dataset acquisition, exploratory data analysis (`src/analysis.py`), multi-page executive UI/UX architecture, standalone 3D SVG brand identity, and overview/category visualizations. |
| **Abdur Rehman Jadoon** | `FA23-BCS-006` | Universal Kaggle CSV ingestion (`src/data_loader.py`), preprocessing & deduplication pipeline (`src/preprocessing.py`), fuzzy Levenshtein category typo repair (`src/categorization.py`), and Data Cleanup / Transactions pages. |

---

## 12. Limitations and Future Work

- **Linearity Assumption:** Simple Linear Regression models a constant monthly slope and does not explicitly capture recurring seasonal cycles (e.g., holiday or annual spikes). Future iterations can incorporate seasonal dummy variables, Prophet, or SARIMA models.
- **Extreme Outlier Sensitivity:** As observed in `budgetwise_finance_dataset.csv`, unclipped extreme values skew OLS fits; adding an optional IQR outlier-capping toggle will further stabilize forecasts.
- **Category-Level Forecasting:** Extending regression forecasting from aggregate monthly expenditure to individual categories (e.g., predicting next month's `Food` vs. `Utilities` separately).

---

## 13. Conclusion

ExpenseWise demonstrates a complete, practical application of Data Science Fundamentals—from ingesting messy, real-world Kaggle CSV datasets and repairing thousands of data-quality defects, through clear exploratory visual storytelling, to honest chronological-holdout Linear Regression forecasting. By packaging rigorous data science methodology inside a clean, decluttered, multi-page interface, ExpenseWise transforms raw financial spreadsheets into immediate personal budgeting clarity.

---

## 14. References

1. McKinney, W. (2022). *Python for Data Analysis* (3rd ed.). O'Reilly Media.
2. Pedregosa, F., et al. (2011). *Scikit-learn: Machine Learning in Python*. Journal of Machine Learning Research, 12, 2825–2830.
3. Kaggle Dataset: *Personal Finance Data* — `https://www.kaggle.com/datasets/ramyapintchy/personal-finance-data`
4. Kaggle Dataset: *BudgetWise Personal Finance Dataset* — `https://www.kaggle.com/datasets/mohammedarfathr/budgetwise-personal-finance-dataset`
5. Kaggle Dataset: *Daily Transactions Dataset* — `https://www.kaggle.com/datasets/prasad22/daily-transactions-dataset`
