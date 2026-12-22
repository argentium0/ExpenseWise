# ExpenseWise — Simple Project Guide

**A Plain-English Walkthrough of How ExpenseWise Works**

**Team:** Muhammad Abdullah (`FA23-BCS-051`) · Abdul Ahad (`FA23-BCS-005`) · Abdur Rehman Jadoon (`FA23-BCS-006`)  
**Subject:** Data Science Fundamentals — **Instructor:** Dr. Fiaz Gul

---

## 1. What Is ExpenseWise?

**ExpenseWise** is a personal finance web app that turns any messy expense spreadsheet (CSV file) into clear monthly charts, spending breakdowns, and a next-month spending estimate.

Instead of manually sorting rows in Excel, you simply drop in a CSV file (such as a Kaggle personal finance dataset or your own expense tracker export), and ExpenseWise automatically:
1. **Cleans the file** (removes duplicate rows, fixes messy dates and currency symbols, and repairs misspelled categories).
2. **Shows your financial overview** (total income, total spent, savings, and monthly spending charts).
3. **Breaks down where your money goes** (ranked categories, percentage share donut chart, and plain-English takeaways).
4. **Predicts next month's spending** (forecasts 1 to 6 months ahead with a realistic expected range).
5. **Lets you export the cleaned CSV** in one click.

---

## 2. How to Install and Run ExpenseWise

### Requirements
- Python 3.10 or higher

### Step 1 — Install Libraries
Open a terminal inside the project folder and run:
```powershell
python -m pip install -r requirements.txt
```

### Step 2 — Launch the App
```powershell
python -m streamlit run app.py
```

### Step 3 — Upload a CSV File
Your browser will open at `http://localhost:8501`. Click **Select CSV File** (or drag and drop a file) and pick any CSV from the `datasets/` folder—for example, `Personal_Finance_Dataset.csv` or `budgetwise_synthetic_dirty.csv`.

---

## 3. Page-by-Page Walkthrough

ExpenseWise organizes every part of the workflow onto its own clean, separate page:

| Page | Purpose | Key Features |
| :--- | :--- | :--- |
| **Start Screen (Upload)** | Load your chosen CSV | Drag-and-drop CSV upload, currency auto-detection (`$`, `Rs.`, `₹`, `€`, `£`), and an automatic column matcher if your file uses custom headers. |
| **1. Overview** | Monthly big picture | 4 summary cards, Monthly Budget Goal slider, and interactive Monthly Bars / Trend Line chart. Adapts automatically if your CSV only has expenses (no income). |
| **2. Categories** | Where money goes | Ranked category bars, Category Share donut chart, click-to-inspect category popups, and 3 auto-generated plain-English insights. |
| **3. Forecast** | Future spending estimate | Predicts 1 to 6 upcoming months using Linear Regression, shows an expected low–high range, and explains reliability in plain English. |
| **4. Data Cleanup** | Cleaning audit | Shows exact counts of original rows, duplicates removed, incomplete rows skipped, categories repaired, and sample cleaned rows. |
| **5. Outliers** | Spot extreme spikes | Uses per-category IQR limits (`3×` or `1.5×`) to remove or cap extreme amounts, displays a log-scale outlier chart, and shows live Before vs. After forecast error. |
| **6. Transactions** | Explore & edit records | Search bar, `All / Expenses / Income` filter, `+ Add Entry` drawer to add new live records, and **Download Cleaned CSV**. |
| **7. Team** | Contributors | Highlights each team member's role in building ExpenseWise. |

---

## 4. Included Kaggle CSV Datasets (`datasets/`)

Four real-world Kaggle CSV files are included in `datasets/` so you can test every capability immediately:

1. **`Personal_Finance_Dataset.csv`** *(1,500 rows, 2020–2024)* — Clean, balanced 5-year income & expense history. Best for a crisp first walkthrough.
2. **`Daily Household Transactions.csv`** *(2,461 rows, 2015–2018)* — Real household records in Indian Rupees (`INR` / `₹`) with payment modes and subcategories.
3. **`budgetwise_finance_dataset.csv`** *(15,900 rows, 2021–2024)* — Large dataset containing typos (`Educaton`, `Utilties`, `Rentt`) and duplicates.
4. **`budgetwise_synthetic_dirty.csv`** *(15,836 rows, 2019–2022)* — Extra-messy dataset with `$143` strings, text dates (`December 22 2021`), and 200+ misspelled category variations to showcase **Page 4 (Data Cleanup)**.

---

## 5. Complete Project Folder Structure

```text
dsproject/
├── app.py                              # Main Streamlit entry point
├── requirements.txt                    # Python dependencies
├── README.md                           # Project overview for GitHub
├── assets/
│   └── expensewise_logo.svg            # Standalone 3D geometric symbol logo
├── datasets/                           # 4 real-world Kaggle CSV datasets
│   ├── Personal_Finance_Dataset.csv
│   ├── Daily Household Transactions.csv
│   ├── budgetwise_finance_dataset.csv
│   └── budgetwise_synthetic_dirty.csv
├── docs/                               # Technical Report, Simple Guide & Viva Voce
├── src/
│   ├── data_loader.py                  # CSV loading & flexible column mapping
│   ├── categorization.py               # Category & payment method standardization
│   ├── preprocessing.py                # Deduplication, date/amount cleaning & monthly totals
│   ├── analysis.py                     # Financial KPIs & interactive Plotly charts
│   ├── prediction.py                   # Linear Regression & MAE evaluation
│   └── frontend/
│       ├── builder.py                  # Compiles the multi-page web app + 3D SVG logo
│       ├── template_50.html            # 6-page layout & upload onboarding screen
│       ├── styles_50.css               # Midnight Navy / Moon White / Safety Orange theme
│       └── app_50.js                   # Universal CSV parser, fuzzy cleaner, charts & OLS ML
└── tests/
    └── test_pipeline.py                # 9 automated pytest checks
```

---

## 6. Running Automated Tests

To confirm all cleaning, forecasting, logo, and multi-page UI checks pass:

```powershell
python -m pytest -v
```

Expected output: **11 passed**.
