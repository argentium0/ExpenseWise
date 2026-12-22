/* ==========================================================================
   EXPENSEWISE — UNIVERSAL KAGGLE CSV ENGINE & BEGINNER-FRIENDLY ANALYTICS
   - Requires user CSV upload (no preloaded sample dataset)
   - RFC-4180 CSV parser with DD/MM/YYYY & MM/DD/YYYY auto-detection
   - Interactive column-matcher fallback for custom CSV schemas
   - Automatic duplicate, missing-value, date, and category cleanup
   - Linear Regression monthly spending forecast with plain-English reliability
   ========================================================================== */
(function () {
  "use strict";

  const PALETTE = {
    navy: "#020930",
    navyMid: "#1E2D78",
    orange: "#FF5A1F",
    slate: "#5A627A",
    pos: "#059669",
    series: ["#FF5A1F", "#020930", "#1E2D78", "#5A627A", "#8B93A8", "#FF8B61", "#C0C6D4"],
  };

  const STATE = {
    activePage: "overview",
    fileName: "",
    currency: "$",
    rawGrid: null,
    transactions: [],
    handledTransactions: [],
    cleanupReport: null,
    outlierMethod: "remove",
    outlierMultiplier: 3.0,
    outlierAnalysis: null,
    selectedPeriod: "ALL",
    selectedCategories: new Set(),
    budgetGoal: 1000,
    cashflowMode: "bars",
    forecastHorizon: 3,
    txTypeFilter: "All",
    txSearch: "",
    computed: null,
  };

  // ── Formatting & Escaping Helpers ────────────────────────────────────────
  function escapeHtml(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtMoney(amount, decimalsIfSmall = false) {
    const num = Number(amount) || 0;
    const sign = num < 0 ? "-" : "";
    const abs = Math.abs(num);
    const cur = STATE.currency;
    if (decimalsIfSmall && abs < 1000) {
      return sign + cur + abs.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    return sign + cur + Math.round(abs).toLocaleString("en-US");
  }

  function fmtCompact(amount) {
    const num = Number(amount) || 0;
    const sign = num < 0 ? "-" : "";
    const abs = Math.abs(num);
    const cur = STATE.currency;
    if (abs >= 1e9) {
      return { main: sign + cur + (abs / 1e9).toFixed(2) + "B", exact: "Exact: " + fmtMoney(num) };
    }
    if (abs >= 1e6) {
      return { main: sign + cur + (abs / 1e6).toFixed(2) + "M", exact: "Exact: " + fmtMoney(num) };
    }
    return { main: fmtMoney(num), exact: "" };
  }

  function fmtAxisTick(val) {
    const abs = Math.abs(val);
    const sign = val < 0 ? "-" : "";
    const cur = STATE.currency.trim();
    const sep = cur.length > 1 ? " " : "";
    if (abs >= 1e6) return `${sign}${cur}${sep}${(abs / 1e6).toFixed(1)}M`;
    if (abs >= 1e3) return `${sign}${cur}${sep}${(abs / 1e3).toFixed(abs >= 1e4 ? 0 : 1)}k`;
    return `${sign}${cur}${sep}${Math.round(abs)}`;
  }

  function showToast(msg) {
    const stack = document.getElementById("toastStack");
    if (!stack) return;
    const item = document.createElement("div");
    item.className = "toast-msg";
    item.textContent = msg;
    stack.appendChild(item);
    setTimeout(() => {
      item.style.opacity = "0";
      item.style.transition = "opacity 0.25s ease";
      setTimeout(() => item.remove(), 260);
    }, 3000);
  }

  // ── RFC-4180 CSV Grid Tokenizer (handles quoted commas, ; or , or \t) ────
  function parseCsvGrid(rawText) {
    const text = String(rawText || "").replace(/^\uFEFF/, "").trim();
    if (!text) return [];

    // Detect delimiter from first line outside quotes
    const firstLine = text.split(/\r?\n/)[0] || "";
    const countOutsideQuotes = (line, ch) => {
      let inQ = false, c = 0;
      for (let i = 0; i < line.length; i++) {
        if (line[i] === '"') inQ = !inQ;
        else if (!inQ && line[i] === ch) c++;
      }
      return c;
    };
    const commas = countOutsideQuotes(firstLine, ",");
    const semis = countOutsideQuotes(firstLine, ";");
    const tabs = countOutsideQuotes(firstLine, "\t");
    const delim = tabs > commas && tabs > semis ? "\t" : semis > commas ? ";" : ",";

    const rows = [];
    let row = [];
    let cur = "";
    let inQuotes = false;

    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (inQuotes) {
        if (ch === '"') {
          if (text[i + 1] === '"') {
            cur += '"';
            i++;
          } else {
            inQuotes = false;
          }
        } else {
          cur += ch;
        }
      } else {
        if (ch === '"') {
          inQuotes = true;
        } else if (ch === delim) {
          row.push(cur.trim());
          cur = "";
        } else if (ch === "\r" || ch === "\n") {
          if (ch === "\r" && text[i + 1] === "\n") i++;
          row.push(cur.trim());
          if (row.some((cell) => cell !== "")) rows.push(row);
          row = [];
          cur = "";
        } else {
          cur += ch;
        }
      }
    }
    row.push(cur.trim());
    if (row.some((cell) => cell !== "")) rows.push(row);
    return rows;
  }

  // ── Smart Column Detection for Kaggle & Bank CSVs ────────────────────────
  function autoDetectColumns(headers) {
    const norm = headers.map((h) =>
      String(h || "")
        .toLowerCase()
        .replace(/[_\-]+/g, " ")
        .replace(/\s+/g, " ")
        .trim()
    );

    const findCol = (exactList, partialList = []) => {
      for (const target of exactList) {
        const idx = norm.indexOf(target);
        if (idx !== -1) return idx;
      }
      for (const part of partialList) {
        const idx = norm.findIndex((h) => h.includes(part));
        if (idx !== -1) return idx;
      }
      return -1;
    };

    const dateIdx = findCol(
      ["date", "transaction date", "tx date", "datetime", "timestamp", "trans date", "posted date", "day"],
      ["date", "time"]
    );
    const amountIdx = findCol(
      ["amount", "value", "cost", "price", "total", "spend", "spending", "expense amount", "inr", "usd", "pkr"],
      ["amount", "spend", "cost", "value", "price"]
    );
    const debitIdx = findCol(["debit", "withdrawal", "outflow", "expense", "paid out"], ["debit", "withdraw"]);
    const creditIdx = findCol(["credit", "deposit", "inflow", "paid in"], ["credit", "deposit"]);
    const categoryIdx = findCol(
      ["category", "subcategory", "sub category", "expense category", "group", "type category", "bucket", "department"],
      ["categ", "group", "bucket"]
    );
    const typeIdx = findCol(
      ["type", "transaction type", "income/expense", "income expense", "tx type", "flow", "dr/cr", "cr/dr", "direction"],
      ["income/expense", "transaction type", "dr/cr"]
    );
    const methodIdx = findCol(
      ["payment method", "mode", "payment mode", "method", "account", "channel", "payment", "instrument"],
      ["payment", "mode", "account", "method"]
    );
    const descIdx = findCol(
      ["description", "transaction description", "note", "notes", "remarks", "details", "narration", "merchant", "payee", "title", "item"],
      ["desc", "note", "merchant", "narrat", "detail", "title"]
    );
    const currencyIdx = findCol(["currency", "curr", "ccy"], ["currency"]);

    return { dateIdx, amountIdx, debitIdx, creditIdx, categoryIdx, typeIdx, methodIdx, descIdx, currencyIdx };
  }

  // ── Column-Aware Date Parser (supports ISO, DD/MM/YYYY, MM/DD/YYYY, Text)
  function detectDayFirst(rows, dateIdx) {
    let firstGt12 = 0;
    let secondGt12 = 0;
    const sampleLimit = Math.min(rows.length, 250);
    for (let i = 1; i < sampleLimit; i++) {
      const raw = String(rows[i][dateIdx] || "").trim();
      const m = raw.match(/^(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{2,4})/);
      if (m) {
        const a = Number(m[1]), b = Number(m[2]);
        if (a > 12 && a <= 31) firstGt12++;
        if (b > 12 && b <= 31) secondGt12++;
      }
    }
    return firstGt12 >= secondGt12;
  }

  function parseDateValue(raw, dayFirst) {
    if (!raw) return null;
    const s = String(raw).trim();
    if (!s) return null;

    // 1. YYYY-MM-DD or YYYY/MM/DD (with optional time)
    let m = s.match(/^(\d{4})[\/\-\.](\d{1,2})[\/\-\.](\d{1,2})/);
    if (m) {
      const y = Number(m[1]), mo = Number(m[2]), d = Number(m[3]);
      if (mo >= 1 && mo <= 12 && d >= 1 && d <= 31) {
        return `${y}-${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
      }
    }

    // 2. DD/MM/YYYY or MM/DD/YYYY (with optional 2-digit year or time)
    m = s.match(/^(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{2,4})/);
    if (m) {
      let a = Number(m[1]), b = Number(m[2]), y = Number(m[3]);
      if (y < 100) y += y >= 70 ? 1900 : 2000;
      let day = dayFirst ? a : b;
      let mo = dayFirst ? b : a;
      if (mo > 12 && day <= 12) {
        const tmp = mo;
        mo = day;
        day = tmp;
      }
      if (mo >= 1 && mo <= 12 && day >= 1 && day <= 31) {
        return `${y}-${String(mo).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
      }
    }

    // 3. Fallback native Date parse (e.g., "Mar 15, 2024", "15 Mar 2024")
    const dt = new Date(s);
    if (!isNaN(dt.getTime())) {
      const y = dt.getFullYear();
      const mo = String(dt.getMonth() + 1).padStart(2, "0");
      const d = String(dt.getDate()).padStart(2, "0");
      if (y >= 1990 && y <= 2100) return `${y}-${mo}-${d}`;
    }
    return null;
  }

  // ── Category & Currency Cleaners ─────────────────────────────────────────
  const CATEGORY_SYNONYMS = {
    groceries: "Food & Groceries",
    grocery: "Food & Groceries",
    food: "Food & Groceries",
    "food & dining": "Food & Groceries",
    "food & drink": "Food & Groceries",
    "food and drink": "Food & Groceries",
    dining: "Food & Groceries",
    "dining out": "Food & Groceries",
    restaurant: "Food & Groceries",
    restaurants: "Food & Groceries",
    cafeteria: "Food & Groceries",
    coffee: "Food & Groceries",
    snacks: "Food & Groceries",
    transportation: "Transport",
    transport: "Transport",
    commute: "Transport",
    fuel: "Transport",
    petrol: "Transport",
    gas: "Transport",
    uber: "Transport",
    "uber/indrive": "Transport",
    "ride share": "Transport",
    "public transport": "Transport",
    utilities: "Bills & Utilities",
    utility: "Bills & Utilities",
    bills: "Bills & Utilities",
    "bills & utilities": "Bills & Utilities",
    electricity: "Bills & Utilities",
    internet: "Bills & Utilities",
    "internet bill": "Bills & Utilities",
    "mobile package": "Bills & Utilities",
    phone: "Bills & Utilities",
    water: "Bills & Utilities",
    clothes: "Shopping",
    clothing: "Shopping",
    apparel: "Shopping",
    shopping: "Shopping",
    electronics: "Shopping",
    "online order": "Shopping",
    daraz: "Shopping",
    amazon: "Shopping",
    medical: "Healthcare",
    health: "Healthcare",
    "health & fitness": "Healthcare",
    healthcare: "Healthcare",
    pharmacy: "Healthcare",
    hospital: "Healthcare",
    books: "Education",
    "books & notes": "Education",
    tuition: "Education",
    education: "Education",
    course: "Education",
    "course fee": "Education",
    rent: "Rent",
    travel: "Travel",
    tourism: "Travel",
    entertainment: "Entertainment",
    subscription: "Bills & Utilities",
    savings: "Savings & Investment",
    investment: "Savings & Investment",
    others: "Other",
    other: "Other",
  };

  const FUZZY_TARGETS = [
    ["food", "Food & Groceries"],
    ["foods", "Food & Groceries"],
    ["grocery", "Food & Groceries"],
    ["rent", "Rent"],
    ["travel", "Travel"],
    ["utilities", "Bills & Utilities"],
    ["utility", "Bills & Utilities"],
    ["bills", "Bills & Utilities"],
    ["education", "Education"],
    ["entertainment", "Entertainment"],
    ["health", "Healthcare"],
    ["healthcare", "Healthcare"],
    ["shopping", "Shopping"],
    ["transport", "Transport"],
    ["savings", "Savings & Investment"],
    ["investment", "Savings & Investment"],
    ["others", "Other"],
    ["other", "Other"],
  ];

  function editDistance(a, b) {
    if (Math.abs(a.length - b.length) > 2) return 99;
    const dp = Array.from({ length: a.length + 1 }, (_, i) => [i]);
    for (let j = 1; j <= b.length; j++) dp[0][j] = j;
    for (let i = 1; i <= a.length; i++) {
      for (let j = 1; j <= b.length; j++) {
        dp[i][j] =
          a[i - 1] === b[j - 1]
            ? dp[i - 1][j - 1]
            : 1 + Math.min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1]);
      }
    }
    return dp[a.length][b.length];
  }

  const INCOME_KEYWORDS = new Set([
    "income",
    "salary",
    "paycheck",
    "allowance",
    "stipend",
    "monthly stipend",
    "freelance",
    "bonus",
    "dividend",
    "interest",
    "deposit",
    "credit",
    "cr",
    "inflow",
    "transfer-in",
  ]);

  function tidyCategory(rawCat, txType, rawDesc) {
    if (txType === "Income") {
      const cleanedInc = String(rawCat || "").trim();
      if (!cleanedInc) return "Income";
      return cleanedInc.replace(/\s+/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
    }
    let s = String(rawCat || "").trim();
    let wasImputed = false;
    if (!s || s.toLowerCase() === "nan" || s.toLowerCase() === "null" || s.toLowerCase() === "none") {
      wasImputed = true;
      const d = String(rawDesc || "").toLowerCase();
      if (/grocery|food|lunch|dinner|cafe|coffee|restaurant/.test(d)) s = "Food & Groceries";
      else if (/uber|bus|fuel|gas|train|taxi|ride|flight/.test(d)) s = "Transport";
      else if (/rent|electric|internet|wifi|water|phone|bill/.test(d)) s = "Bills & Utilities";
      else if (/book|tuition|course|school|college/.test(d)) s = "Education";
      else if (/doctor|pharmacy|clinic|health|med/.test(d)) s = "Healthcare";
      else s = "Other";
    }
    const lower = s.toLowerCase().replace(/\s+/g, " ");
    if (CATEGORY_SYNONYMS[lower]) {
      return { category: CATEGORY_SYNONYMS[lower], standardized: CATEGORY_SYNONYMS[lower] !== s, imputed: wasImputed };
    }
    // Fuzzy repair for noisy Kaggle datasets with typos (e.g. "Educaton", "Utilties", "Reent", "Fod", "Travl")
    for (const [word, canonical] of FUZZY_TARGETS) {
      const maxDist = word.length <= 4 ? 1 : 2;
      if (editDistance(lower, word) <= maxDist) {
        return { category: canonical, standardized: true, imputed: wasImputed };
      }
    }
    const titled = lower.replace(/\b\w/g, (c) => c.toUpperCase());
    return { category: titled, standardized: titled !== s, imputed: wasImputed };
  }

  function detectCurrencySymbol(headers, rows, amountIdx, currencyIdx = -1) {
    const joinedHeaders = headers.join(" ").toLowerCase();
    if (/\binr\b|₹|rupee/.test(joinedHeaders)) return "₹";
    if (/\bpkr\b|rs\.?/.test(joinedHeaders)) return "Rs. ";
    if (/\beur\b|€/.test(joinedHeaders)) return "€";
    if (/\bgbp\b|£/.test(joinedHeaders)) return "£";
    if (/\busd\b|\$/.test(joinedHeaders)) return "$";

    const limit = Math.min(rows.length, 60);
    for (let i = 1; i < limit; i++) {
      if (currencyIdx >= 0) {
        const ccy = String(rows[i][currencyIdx] || "").trim().toUpperCase();
        if (ccy === "INR") return "₹";
        if (ccy === "PKR") return "Rs. ";
        if (ccy === "EUR") return "€";
        if (ccy === "GBP") return "£";
        if (ccy === "USD") return "$";
      }
      const cell = String(rows[i][amountIdx] || "");
      if (cell.includes("₹")) return "₹";
      if (/Rs\.?/i.test(cell)) return "Rs. ";
      if (cell.includes("€")) return "€";
      if (cell.includes("£")) return "£";
      if (cell.includes("$")) return "$";
    }
    return "$";
  }

  // ── Process Uploaded CSV Grid with Column Indices ────────────────────────
  function ingestMappedCsv(rows, mapping, fileName) {
    const headers = rows[0];
    const initialRows = rows.length - 1;
    const dayFirst = detectDayFirst(rows, mapping.dateIdx);

    const gateCur = document.getElementById("gateCurrencySelect").value;
    if (gateCur === "AUTO") {
      STATE.currency = detectCurrencySymbol(
        headers,
        rows,
        mapping.amountIdx >= 0 ? mapping.amountIdx : mapping.debitIdx,
        mapping.currencyIdx ?? -1
      );
    } else {
      STATE.currency = gateCur;
    }
    document.getElementById("headerCurrencySelect").value = STATE.currency;

    const seenKeys = new Set();
    let duplicatesRemoved = 0;
    let invalidDropped = 0;
    let missingFilled = 0;
    let categoriesTidied = 0;

    const cleaned = [];

    for (let i = 1; i < rows.length; i++) {
      const r = rows[i];
      const rawLineKey = r.join("|").toLowerCase();
      if (seenKeys.has(rawLineKey)) {
        duplicatesRemoved++;
        continue;
      }
      seenKeys.add(rawLineKey);

      const isoDate = parseDateValue(r[mapping.dateIdx], dayFirst);
      if (!isoDate) {
        invalidDropped++;
        continue;
      }

      // Amount & Flow Type extraction
      let amount = NaN;
      let signedNegative = false;
      let inferredTypeFromSplitCols = null;

      if (mapping.amountIdx >= 0) {
        const rawAmt = String(r[mapping.amountIdx] ?? "").replace(/[^0-9.\-]+/g, "");
        const parsed = parseFloat(rawAmt);
        if (!isNaN(parsed) && parsed !== 0) {
          amount = Math.abs(parsed);
          signedNegative = parsed < 0;
        }
      } else if (mapping.debitIdx >= 0 || mapping.creditIdx >= 0) {
        const dVal = mapping.debitIdx >= 0 ? parseFloat(String(r[mapping.debitIdx] ?? "").replace(/[^0-9.\-]+/g, "")) : 0;
        const cVal = mapping.creditIdx >= 0 ? parseFloat(String(r[mapping.creditIdx] ?? "").replace(/[^0-9.\-]+/g, "")) : 0;
        if (dVal && Math.abs(dVal) > 0) {
          amount = Math.abs(dVal);
          inferredTypeFromSplitCols = "Expense";
        } else if (cVal && Math.abs(cVal) > 0) {
          amount = Math.abs(cVal);
          inferredTypeFromSplitCols = "Income";
        }
      }

      if (isNaN(amount) || amount <= 0) {
        invalidDropped++;
        continue;
      }

      const rawCat = mapping.categoryIdx >= 0 ? r[mapping.categoryIdx] : "";
      const rawDesc = mapping.descIdx >= 0 ? r[mapping.descIdx] : "";
      const rawType = mapping.typeIdx >= 0 ? String(r[mapping.typeIdx] || "").trim().toLowerCase() : "";
      const rawMethod = mapping.methodIdx >= 0 ? String(r[mapping.methodIdx] || "").trim() : "";

      let txType = "Expense";
      if (inferredTypeFromSplitCols) {
        txType = inferredTypeFromSplitCols;
      } else if (rawType) {
        if (
          INCOME_KEYWORDS.has(rawType) ||
          rawType.includes("income") ||
          rawType.includes("credit") ||
          rawType.includes("deposit") ||
          rawType === "in"
        ) {
          txType = "Income";
        } else {
          txType = "Expense";
        }
      } else if (INCOME_KEYWORDS.has(String(rawCat || "").trim().toLowerCase())) {
        txType = "Income";
      } else if (signedNegative) {
        txType = "Expense";
      }

      const catInfo =
        txType === "Income"
          ? { category: tidyCategory(rawCat, "Income", rawDesc), standardized: false, imputed: false }
          : tidyCategory(rawCat, "Expense", rawDesc);

      if (catInfo.imputed) missingFilled++;
      if (catInfo.standardized) categoriesTidied++;

      let method = rawMethod;
      if (!method || method.toLowerCase() === "nan" || method.toLowerCase() === "null") {
        method = "Unspecified";
        if (mapping.methodIdx >= 0) missingFilled++;
      } else {
        method = method.replace(/\s+/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
      }

      const desc = rawDesc && rawDesc.toLowerCase() !== "nan" ? String(rawDesc).trim() : `${catInfo.category} entry`;

      cleaned.push({
        transaction_date: isoDate,
        year_month: isoDate.slice(0, 7),
        year: isoDate.slice(0, 4),
        category: catInfo.category,
        description: desc,
        amount: Math.round(amount * 100) / 100,
        transaction_type: txType,
        payment_method: method,
      });
    }

    const errBox = document.getElementById("uploadErrorBox");
    if (!cleaned.length) {
      errBox.textContent =
        "We couldn't find any valid dated rows with positive amounts using those columns. Please verify your CSV or adjust the column match below.";
      errBox.classList.add("visible");
      openColumnMapper(rows, mapping);
      return;
    }

    errBox.classList.remove("visible");
    document.getElementById("columnMapperBox").classList.remove("visible");

    cleaned.sort((a, b) => a.transaction_date.localeCompare(b.transaction_date));

    STATE.fileName = fileName || "uploaded.csv";
    STATE.transactions = cleaned;
    STATE.cleanupReport = {
      initialRows,
      duplicatesRemoved,
      invalidDropped,
      missingFilled,
      categoriesTidied,
      finalRows: cleaned.length,
    };

    // Initialize outlier handling, filters & smart auto-scaled budget goal slider
    applyOutlierWorkflow();
    STATE.selectedPeriod = "ALL";
    const activeTx = STATE.handledTransactions;
    STATE.selectedCategories = new Set(
      activeTx.filter((t) => t.transaction_type === "Expense").map((t) => t.category)
    );
    if (STATE.selectedCategories.size === 0) {
      activeTx.forEach((t) => STATE.selectedCategories.add(t.category));
    }

    calibrateBudgetSlider();

    // Switch from Upload Gate -> Clean Dashboard
    document.getElementById("uploadGate").classList.add("hidden");
    document.getElementById("dashboardWorkspace").classList.add("active");
    document.getElementById("activeFileBadge").textContent =
      `${STATE.fileName} · ${activeTx.length.toLocaleString("en-US")} rows`;

    // Default date input in Add Entry drawer to latest CSV date
    document.getElementById("addDateInput").value = cleaned[cleaned.length - 1].transaction_date;

    renderFilterControls();
    refreshDashboard();
    switchToPage("overview");
    const outCount = STATE.outlierAnalysis ? STATE.outlierAnalysis.outliersDetected : 0;
    showToast(
      outCount > 0
        ? `Loaded ${cleaned.length.toLocaleString("en-US")} rows (${outCount} outliers handled)`
        : `Loaded & cleaned ${cleaned.length.toLocaleString("en-US")} records from ${STATE.fileName}`
    );
  }

  function openColumnMapper(rows, detected) {
    const headers = rows[0];
    const box = document.getElementById("columnMapperBox");
    const fillSelect = (selId, selectedIdx, allowNone = false) => {
      const sel = document.getElementById(selId);
      let opts = allowNone ? '<option value="-1">-- None (All Expenses) --</option>' : "";
      headers.forEach((h, i) => {
        const label = h || `Column ${i + 1}`;
        opts += `<option value="${i}" ${i === selectedIdx ? "selected" : ""}>${escapeHtml(label)}</option>`;
      });
      sel.innerHTML = opts;
    };

    fillSelect("mapDateCol", detected.dateIdx >= 0 ? detected.dateIdx : 0);
    fillSelect("mapAmountCol", detected.amountIdx >= 0 ? detected.amountIdx : Math.min(1, headers.length - 1));
    fillSelect("mapCategoryCol", detected.categoryIdx >= 0 ? detected.categoryIdx : Math.min(2, headers.length - 1));
    fillSelect("mapTypeCol", detected.typeIdx, true);
    box.classList.add("visible");
  }

  function handleCsvFile(file) {
    if (!file) return;
    const errBox = document.getElementById("uploadErrorBox");
    errBox.classList.remove("visible");

    const reader = new FileReader();
    reader.onload = (ev) => {
      const grid = parseCsvGrid(ev.target.result);
      if (grid.length < 2) {
        errBox.textContent = "This CSV file appears to be empty or only has a header row.";
        errBox.classList.add("visible");
        return;
      }
      STATE.rawGrid = grid;
      STATE.pendingFileName = file.name;
      const detected = autoDetectColumns(grid[0]);

      const hasAmount = detected.amountIdx >= 0 || detected.debitIdx >= 0 || detected.creditIdx >= 0;
      if (detected.dateIdx < 0 || !hasAmount) {
        openColumnMapper(grid, detected);
        return;
      }
      ingestMappedCsv(grid, detected, file.name);
    };
    reader.readAsText(file);
  }

  // ── Per-Category IQR Outlier Detection & Handling (mirrors src/outliers.py)
  const OUTLIER_MIN_GROUP = 8;
  const OUTLIER_SPREAD_FLOOR = 0.10;

  function linearQuantile(sorted, q) {
    if (!sorted.length) return 0;
    const pos = (sorted.length - 1) * q;
    const lo = Math.floor(pos);
    const hi = Math.ceil(pos);
    if (lo === hi) return sorted[lo];
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
  }

  function computeQuickHoldoutMae(txList) {
    const mMap = new Map();
    txList.forEach((t) => {
      if (t.transaction_type === "Expense") {
        mMap.set(t.year_month, (mMap.get(t.year_month) || 0) + t.amount);
      }
    });
    const months = Array.from(mMap.entries())
      .sort((a, b) => a[0].localeCompare(b[0]))
      .map((e, i) => ({ x: i + 1, y: e[1] }));
    if (months.length < 3) return null;

    const fit = (arr) => {
      const n = arr.length;
      let sx = 0, sy = 0, sxy = 0, sxx = 0;
      arr.forEach((p) => { sx += p.x; sy += p.y; sxy += p.x * p.y; sxx += p.x * p.x; });
      const d = n * sxx - sx * sx;
      const slope = d !== 0 ? (n * sxy - sx * sy) / d : 0;
      return { slope, intercept: (sy - slope * sx) / n };
    };
    if (months.length >= 5) {
      const nTest = Math.max(2, Math.round(months.length * 0.2));
      const nTrain = months.length - nTest;
      const f = fit(months.slice(0, nTrain));
      const test = months.slice(nTrain);
      return test.reduce((s, p) => s + Math.abs(p.y - Math.max(0, f.intercept + f.slope * p.x)), 0) / nTest;
    }
    const f = fit(months);
    return months.reduce((s, p) => s + Math.abs(p.y - Math.max(0, f.intercept + f.slope * p.x)), 0) / months.length;
  }

  function applyOutlierWorkflow() {
    const base = STATE.transactions;
    const method = STATE.outlierMethod;
    const mult = STATE.outlierMultiplier;

    const groups = new Map();
    base.forEach((t) => {
      const key = `${t.transaction_type}||${t.category}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(t.amount);
    });

    const fenceMap = new Map();
    const fencesList = [];
    let groupsSkipped = 0;

    groups.forEach((vals, key) => {
      if (vals.length < OUTLIER_MIN_GROUP) {
        groupsSkipped++;
        return;
      }
      const sorted = vals.slice().sort((a, b) => a - b);
      const q1 = linearQuantile(sorted, 0.25);
      const median = linearQuantile(sorted, 0.50);
      const q3 = linearQuantile(sorted, 0.75);
      const iqr = Math.max(q3 - q1, OUTLIER_SPREAD_FLOOR * Math.abs(median));
      const lower = Math.max(0, q1 - mult * iqr);
      const upper = q3 + mult * iqr;
      const [txType, category] = key.split("||");
      const fence = { key, txType, category, count: vals.length, q1, median, q3, iqr, lower, upper, flagged: 0 };
      fenceMap.set(key, fence);
      fencesList.push(fence);
    });

    const handled = [];
    const flaggedRows = [];
    let highCount = 0;
    let lowCount = 0;
    let amountBefore = 0;
    let amountAfter = 0;

    base.forEach((t) => {
      amountBefore += t.amount;
      const key = `${t.transaction_type}||${t.category}`;
      const f = fenceMap.get(key);
      const isHigh = Boolean(f && t.amount > f.upper);
      const isLow = Boolean(f && t.amount < f.lower);
      const isOutlier = isHigh || isLow;

      if (isOutlier) {
        if (isHigh) highCount++;
        if (isLow) lowCount++;
        f.flagged++;
        flaggedRows.push({
          transaction_date: t.transaction_date,
          transaction_type: t.transaction_type,
          category: t.category,
          description: t.description,
          originalAmount: t.amount,
          fenceLimit: isHigh ? f.upper : f.lower,
          direction: isHigh ? "high" : "low",
        });

        if (method === "remove") {
          return;
        }
        if (method === "cap") {
          const clipped = Math.round((isHigh ? f.upper : f.lower) * 100) / 100;
          amountAfter += clipped;
          handled.push(Object.assign({}, t, { amount: clipped }));
          return;
        }
      }
      amountAfter += t.amount;
      handled.push(t);
    });

    fencesList.sort((a, b) => b.flagged - a.flagged || b.median - a.median);
    flaggedRows.sort((a, b) => b.originalAmount - a.originalAmount);

    STATE.handledTransactions = handled;
    STATE.outlierAnalysis = {
      method,
      multiplier: mult,
      rowsChecked: base.length,
      groupsEvaluated: fencesList.length,
      groupsSkipped,
      outliersDetected: flaggedRows.length,
      highOutliers: highCount,
      lowOutliers: lowCount,
      amountBefore,
      amountAfter,
      amountAdjusted: amountBefore - amountAfter,
      fences: fencesList,
      fenceMap,
      flaggedRows,
      maeBefore: computeQuickHoldoutMae(base),
      maeAfter: computeQuickHoldoutMae(handled),
    };
  }

  // ── Dynamic Budget Goal Slider Auto-Scaler ───────────────────────────────
  function calibrateBudgetSlider() {
    const monthTotals = {};
    STATE.handledTransactions.forEach((t) => {
      if (t.transaction_type === "Expense") {
        monthTotals[t.year_month] = (monthTotals[t.year_month] || 0) + t.amount;
      }
    });
    const vals = Object.values(monthTotals);
    const avgMonthly = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : 1000;

    // Choose clean step size proportional to currency magnitude
    const mag = Math.pow(10, Math.max(0, Math.floor(Math.log10(Math.max(10, avgMonthly))) - 2));
    const step = Math.max(10, Math.round(mag / 2) || 10);
    const min = Math.max(step, Math.floor((avgMonthly * 0.4) / step) * step);
    const max = Math.max(min + step * 10, Math.ceil((avgMonthly * 1.9) / step) * step);
    const def = Math.round(avgMonthly / step) * step;

    const slider = document.getElementById("budgetGoalSlider");
    slider.min = String(min);
    slider.max = String(max);
    slider.step = String(step);
    slider.value = String(def);
    STATE.budgetGoal = def;
  }

  // ── Analytics & Linear Regression Computation ────────────────────────────
  function computeAnalytics() {
    const sourceTx = STATE.handledTransactions;
    const allMonthsSorted = Array.from(new Set(sourceTx.map((t) => t.year_month))).sort();
    let minAllowedMonth = "";
    if (STATE.selectedPeriod === "LAST12" && allMonthsSorted.length > 12) {
      minAllowedMonth = allMonthsSorted[allMonthsSorted.length - 12];
    } else if (STATE.selectedPeriod === "LAST6" && allMonthsSorted.length > 6) {
      minAllowedMonth = allMonthsSorted[allMonthsSorted.length - 6];
    }

    const filtered = sourceTx.filter((t) => {
      if (t.transaction_type === "Expense" && !STATE.selectedCategories.has(t.category)) return false;
      if (minAllowedMonth && t.year_month < minAllowedMonth) return false;
      if (/^\d{4}$/.test(STATE.selectedPeriod) && t.year !== STATE.selectedPeriod) return false;
      return true;
    });

    const monthMap = new Map();
    const catMap = new Map();
    let incomeTxCount = 0;

    filtered.forEach((t) => {
      if (!monthMap.has(t.year_month)) {
        monthMap.set(t.year_month, { year_month: t.year_month, income: 0, expense: 0 });
      }
      const m = monthMap.get(t.year_month);
      if (t.transaction_type === "Income") {
        m.income += t.amount;
        incomeTxCount++;
      } else {
        m.expense += t.amount;
        if (!catMap.has(t.category)) {
          catMap.set(t.category, { category: t.category, total: 0, count: 0 });
        }
        const c = catMap.get(t.category);
        c.total += t.amount;
        c.count++;
      }
    });

    const monthly = Array.from(monthMap.values())
      .sort((a, b) => a.year_month.localeCompare(b.year_month))
      .map((m, idx) => ({
        year_month: m.year_month,
        month_index: idx + 1,
        income: m.income,
        expense: m.expense,
        net: m.income - m.expense,
      }));

    const totalIncome = monthly.reduce((s, m) => s + m.income, 0);
    const totalExpense = monthly.reduce((s, m) => s + m.expense, 0);
    const hasIncome = incomeTxCount > 0 && totalIncome > 0;
    const monthsCount = Math.max(1, monthly.length);
    const avgMonthlyExpense = totalExpense / monthsCount;
    const avgMonthlyIncome = totalIncome / monthsCount;
    const peakMonth = monthly.reduce(
      (best, m) => (m.expense > best.expense ? m : best),
      monthly[0] || { year_month: "--", expense: 0 }
    );

    const categories = Array.from(catMap.values())
      .sort((a, b) => b.total - a.total)
      .map((c) => ({
        category: c.category,
        total: c.total,
        count: c.count,
        avg: c.count ? c.total / c.count : 0,
        share: totalExpense > 0 ? (c.total / totalExpense) * 100 : 0,
      }));

    // Simple Linear Regression on historical monthly expenses + Holdout MAE
    const expenseMonths = monthly.filter((m) => m.expense > 0);
    let forecastModel = null;

    if (expenseMonths.length >= 2) {
      const pts = expenseMonths.map((m, i) => ({ x: i + 1, y: m.expense, year_month: m.year_month }));
      const fitLine = (arr) => {
        const n = arr.length;
        let sx = 0, sy = 0, sxy = 0, sxx = 0;
        arr.forEach((p) => {
          sx += p.x;
          sy += p.y;
          sxy += p.x * p.y;
          sxx += p.x * p.x;
        });
        const denom = n * sxx - sx * sx;
        const slope = denom !== 0 ? (n * sxy - sx * sy) / denom : 0;
        const intercept = (sy - slope * sx) / n;
        return { slope, intercept };
      };

      // Test error on recent unseen 20% of months when >= 5 months exist
      let mae = 0;
      let testedOnRecent = false;
      if (pts.length >= 5) {
        const nTest = Math.max(2, Math.round(pts.length * 0.2));
        const nTrain = pts.length - nTest;
        const trainFit = fitLine(pts.slice(0, nTrain));
        const testSlice = pts.slice(nTrain);
        mae =
          testSlice.reduce((s, p) => s + Math.abs(p.y - Math.max(0, trainFit.intercept + trainFit.slope * p.x)), 0) /
          nTest;
        testedOnRecent = true;
      }

      const fullFit = fitLine(pts);
      const historical = pts.map((p) => {
        const trend = Math.max(0, fullFit.intercept + fullFit.slope * p.x);
        return { year_month: p.year_month, actual: p.y, trend, err: Math.abs(p.y - trend) };
      });
      if (!testedOnRecent) {
        mae = historical.reduce((s, h) => s + h.err, 0) / historical.length;
      }

      const [lastY, lastM] = pts[pts.length - 1].year_month.split("-").map(Number);
      const upcoming = [];
      for (let h = 1; h <= STATE.forecastHorizon; h++) {
        const dt = new Date(lastY, lastM - 1 + h, 1);
        const ym = dt.getFullYear() + "-" + String(dt.getMonth() + 1).padStart(2, "0");
        const pred = Math.max(0, fullFit.intercept + fullFit.slope * (pts.length + h));
        upcoming.push({
          year_month: ym,
          predicted: pred,
          low: Math.max(0, pred - mae),
          high: pred + mae,
        });
      }

      forecastModel = {
        historical,
        upcoming,
        slope: fullFit.slope,
        intercept: fullFit.intercept,
        mae,
        testedOnRecent,
        next: upcoming[0],
      };
    }

    STATE.computed = {
      filtered,
      monthly,
      categories,
      hasIncome,
      totalIncome,
      totalExpense,
      netSaved: totalIncome - totalExpense,
      avgMonthlyIncome,
      avgMonthlyExpense,
      peakMonth,
      forecastModel,
    };
  }

  // ── Filter Controls Renderer ─────────────────────────────────────────────
  function renderFilterControls() {
    const years = Array.from(new Set(STATE.transactions.map((t) => t.year))).sort();
    const totalMonths = new Set(STATE.transactions.map((t) => t.year_month)).size;

    const periods = [{ id: "ALL", label: "All Time" }];
    if (totalMonths > 12) periods.push({ id: "LAST12", label: "Last 12 Mos" });
    if (totalMonths > 6) periods.push({ id: "LAST6", label: "Last 6 Mos" });
    years.slice(-4).forEach((y) => periods.push({ id: y, label: y }));

    const pRow = document.getElementById("periodPills");
    pRow.innerHTML = periods
      .map(
        (p) =>
          `<button type="button" class="pill-btn ${STATE.selectedPeriod === p.id ? "active" : ""}" data-period="${p.id}">${escapeHtml(p.label)}</button>`
      )
      .join("");
    pRow.querySelectorAll("[data-period]").forEach((btn) => {
      btn.addEventListener("click", () => {
        STATE.selectedPeriod = btn.getAttribute("data-period");
        renderFilterControls();
        refreshDashboard();
      });
    });

    const allExpenseCats = Array.from(
      new Set(STATE.transactions.filter((t) => t.transaction_type === "Expense").map((t) => t.category))
    ).sort();

    const cRow = document.getElementById("categoryPills");
    cRow.innerHTML = allExpenseCats
      .slice(0, 14)
      .map(
        (cat) =>
          `<button type="button" class="pill-btn ${STATE.selectedCategories.has(cat) ? "active" : ""}" data-cat="${escapeHtml(cat)}">${escapeHtml(cat)}</button>`
      )
      .join("");
    cRow.querySelectorAll("[data-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cat = btn.getAttribute("data-cat");
        if (STATE.selectedCategories.has(cat) && STATE.selectedCategories.size > 1) {
          STATE.selectedCategories.delete(cat);
        } else {
          STATE.selectedCategories.add(cat);
        }
        renderFilterControls();
        refreshDashboard();
      });
    });
  }

  // ── Floating SVG Chart Tooltip Binder ────────────────────────────────────
  const tipBox = document.getElementById("chartTooltip");
  function bindTooltips(root) {
    if (!root || !tipBox) return;
    root.querySelectorAll("[data-tip]").forEach((el) => {
      el.addEventListener("mouseenter", () => {
        tipBox.innerHTML = el.getAttribute("data-tip");
        tipBox.style.opacity = "1";
      });
      el.addEventListener("mousemove", (e) => {
        tipBox.style.left = Math.min(window.innerWidth - 230, e.clientX + 14) + "px";
        tipBox.style.top = Math.max(12, e.clientY - 48) + "px";
      });
      el.addEventListener("mouseleave", () => {
        tipBox.style.opacity = "0";
      });
    });
  }

  // ── Chart 1: Monthly Spending (& Income if available) ────────────────────
  function renderCashflowChart() {
    const stage = document.getElementById("cashflowChartStage");
    const legend = document.getElementById("cashflowLegend");
    const title = document.getElementById("cashflowChartTitle");
    const c = STATE.computed;

    if (!c.monthly.length) {
      stage.innerHTML = '<div style="padding:56px;text-align:center;color:var(--muted);">No records match the selected filters.</div>';
      return;
    }

    title.textContent = c.hasIncome ? "Monthly Income vs. Spending" : "Monthly Spending Over Time";
    legend.innerHTML = c.hasIncome
      ? `<span><i class="legend-swatch" style="background:#020930;"></i>Income</span>
         <span><i class="legend-swatch" style="background:#FF5A1F;"></i>Spending</span>
         <span><i class="legend-swatch" style="background:#5A627A;"></i>Budget Goal</span>`
      : `<span><i class="legend-swatch" style="background:#020930;"></i>Monthly Spending</span>
         <span><i class="legend-swatch" style="background:#FF5A1F;"></i>Over Budget Goal</span>`;

    const W = 960, H = 285;
    const pad = { l: 78, r: 22, t: 18, b: 42 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;

    const maxY =
      Math.max(
        STATE.budgetGoal,
        ...c.monthly.map((m) => Math.max(m.income, m.expense))
      ) * 1.14 || 1000;
    const yOf = (v) => pad.t + ph - (v / maxY) * ph;
    const xStep = pw / c.monthly.length;

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Monthly Spending Chart">`;
    for (let i = 0; i <= 4; i++) {
      const val = (maxY * i) / 4;
      const y = yOf(val);
      svg += `<line x1="${pad.l}" y1="${y.toFixed(1)}" x2="${W - pad.r}" y2="${y.toFixed(1)}" stroke="rgba(2,9,48,0.065)" stroke-width="1"/>`;
      svg += `<text x="${pad.l - 10}" y="${(y + 4).toFixed(1)}" text-anchor="end" fill="#5A627A" font-family="JetBrains Mono, monospace" font-size="10.5">${escapeHtml(fmtAxisTick(val))}</text>`;
    }

    // Budget Goal dashed line
    const gy = yOf(STATE.budgetGoal);
    svg += `<line x1="${pad.l}" y1="${gy.toFixed(1)}" x2="${W - pad.r}" y2="${gy.toFixed(1)}" stroke="#5A627A" stroke-width="1.4" stroke-dasharray="5,5"/>`;
    svg += `<rect x="${pad.l + 8}" y="${(gy - 16).toFixed(1)}" width="132" height="15" rx="4" fill="rgba(242,242,242,0.92)"/>`;
    svg += `<text x="${pad.l + 14}" y="${(gy - 5).toFixed(1)}" fill="#020930" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700">GOAL ${escapeHtml(fmtMoney(STATE.budgetGoal))}</text>`;

    if (STATE.cashflowMode === "bars") {
      if (c.hasIncome) {
        const bw = Math.max(4, Math.min(16, xStep * 0.34));
        c.monthly.forEach((m, i) => {
          const cx = pad.l + xStep * (i + 0.5);
          const y0 = yOf(0);
          const tip = escapeHtml(
            `<b>${m.year_month}</b><br/>Income: ${fmtMoney(m.income)}<br/>Spent: ${fmtMoney(m.expense)}<br/>Saved: ${fmtMoney(m.net)}`
          );
          svg += `<rect x="${(cx - bw - 1).toFixed(1)}" y="${yOf(m.income).toFixed(1)}" width="${bw}" height="${Math.max(1, y0 - yOf(m.income)).toFixed(1)}" rx="3" fill="${PALETTE.navy}" data-tip="${tip}"/>`;
          svg += `<rect x="${(cx + 1).toFixed(1)}" y="${yOf(m.expense).toFixed(1)}" width="${bw}" height="${Math.max(1, y0 - yOf(m.expense)).toFixed(1)}" rx="3" fill="${PALETTE.orange}" data-tip="${tip}"/>`;
        });
      } else {
        const bw = Math.max(6, Math.min(26, xStep * 0.58));
        c.monthly.forEach((m, i) => {
          const cx = pad.l + xStep * (i + 0.5);
          const y0 = yOf(0);
          const over = m.expense > STATE.budgetGoal;
          const tip = escapeHtml(`<b>${m.year_month}</b><br/>Spent: ${fmtMoney(m.expense)}`);
          svg += `<rect x="${(cx - bw / 2).toFixed(1)}" y="${yOf(m.expense).toFixed(1)}" width="${bw}" height="${Math.max(2, y0 - yOf(m.expense)).toFixed(1)}" rx="4" fill="${over ? PALETTE.orange : PALETTE.navy}" data-tip="${tip}"/>`;
        });
      }
    } else {
      if (c.hasIncome) {
        const incPts = c.monthly.map((m, i) => `${(pad.l + xStep * (i + 0.5)).toFixed(1)},${yOf(m.income).toFixed(1)}`).join(" ");
        svg += `<polyline fill="none" stroke="${PALETTE.navy}" stroke-width="2.5" points="${incPts}"/>`;
      }
      const expPts = c.monthly.map((m, i) => `${(pad.l + xStep * (i + 0.5)).toFixed(1)},${yOf(m.expense).toFixed(1)}`).join(" ");
      svg += `<polyline fill="none" stroke="${PALETTE.orange}" stroke-width="2.7" points="${expPts}"/>`;
      c.monthly.forEach((m, i) => {
        const cx = pad.l + xStep * (i + 0.5);
        const tip = escapeHtml(
          c.hasIncome
            ? `<b>${m.year_month}</b><br/>Income: ${fmtMoney(m.income)}<br/>Spent: ${fmtMoney(m.expense)}`
            : `<b>${m.year_month}</b><br/>Spent: ${fmtMoney(m.expense)}`
        );
        if (c.hasIncome) {
          svg += `<circle cx="${cx.toFixed(1)}" cy="${yOf(m.income).toFixed(1)}" r="4" fill="${PALETTE.navy}" stroke="#FFF" stroke-width="1.5" data-tip="${tip}"/>`;
        }
        svg += `<circle cx="${cx.toFixed(1)}" cy="${yOf(m.expense).toFixed(1)}" r="4.5" fill="${PALETTE.orange}" stroke="#FFF" stroke-width="1.5" data-tip="${tip}"/>`;
      });
    }

    const tickEvery = Math.max(1, Math.ceil(c.monthly.length / 10));
    c.monthly.forEach((m, i) => {
      if (i % tickEvery === 0 || i === c.monthly.length - 1) {
        const cx = pad.l + xStep * (i + 0.5);
        svg += `<text x="${cx.toFixed(1)}" y="${H - 14}" text-anchor="middle" fill="#5A627A" font-family="JetBrains Mono, monospace" font-size="10">${m.year_month}</text>`;
      }
    });

    svg += "</svg>";
    stage.innerHTML = svg;
    bindTooltips(stage);
  }

  // ── Chart 2: Ranked Category Bars & Donut + Plain-English Takeaways ──────
  function renderCategorySection() {
    const barStage = document.getElementById("categoryBarStage");
    const donutStage = document.getElementById("donutChartStage");
    const takeaways = document.getElementById("takeawayList");
    const cats = STATE.computed.categories;

    if (!cats.length) {
      barStage.innerHTML = '<div style="padding:40px;color:var(--muted);">No expense records in current view.</div>';
      donutStage.innerHTML = "";
      takeaways.innerHTML = "";
      return;
    }

    const topCats = cats.slice(0, 8);
    const rowH = 42;
    const W = 620;
    const H = topCats.length * rowH + 20;
    const padL = 132, padR = 148;
    const barMaxW = W - padL - padR;
    const maxTotal = topCats[0].total || 1;

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Top Spending Categories">`;
    topCats.forEach((c, idx) => {
      const y = 8 + idx * rowH;
      const bw = Math.max(6, (c.total / maxTotal) * barMaxW);
      const col = idx === 0 ? PALETTE.orange : idx < 3 ? PALETTE.navy : PALETTE.navyMid;
      const label = c.category.length > 16 ? c.category.slice(0, 15) + "…" : c.category;
      const tip = escapeHtml(
        `<b>${c.category}</b><br/>Total Spent: ${fmtMoney(c.total)}<br/>Purchases: ${c.count} (Avg ${fmtMoney(c.avg, true)})`
      );
      svg += `<g style="cursor:pointer;" data-open-cat="${escapeHtml(c.category)}" data-tip="${tip}">`;
      svg += `<text x="${padL - 12}" y="${y + 19}" text-anchor="end" fill="#020930" font-size="12" font-weight="700">${escapeHtml(label)}</text>`;
      svg += `<rect x="${padL}" y="${y + 4}" width="${barMaxW}" height="22" rx="5" fill="rgba(2,9,48,0.045)"/>`;
      svg += `<rect x="${padL}" y="${y + 4}" width="${bw.toFixed(1)}" height="22" rx="5" fill="${col}"/>`;
      svg += `<text x="${(padL + bw + 8).toFixed(1)}" y="${y + 19}" fill="#020930" font-family="JetBrains Mono, monospace" font-size="11" font-weight="600">${escapeHtml(fmtMoney(c.total))} (${c.share.toFixed(1)}%)</text>`;
      svg += "</g>";
    });
    svg += "</svg>";
    barStage.innerHTML = svg;
    bindTooltips(barStage);

    // Donut chart
    const size = 196, cx = 98, cy = 98, r = 74, sw = 26;
    const circ = 2 * Math.PI * r;
    let offset = 0;
    const comp = fmtCompact(STATE.computed.totalExpense);

    let dSvg = `<svg viewBox="0 0 ${size} ${size}" style="max-width:196px;">`;
    topCats.forEach((c, idx) => {
      const frac = c.share / 100;
      const len = Math.max(0, frac * circ - 1.8);
      const col = PALETTE.series[idx % PALETTE.series.length];
      const tip = escapeHtml(`<b>${c.category}</b><br/>${fmtMoney(c.total)} (${c.share.toFixed(1)}%)`);
      dSvg += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${col}" stroke-width="${sw}"
        stroke-dasharray="${len.toFixed(2)} ${(circ - len).toFixed(2)}"
        stroke-dashoffset="${(-offset).toFixed(2)}"
        transform="rotate(-90 ${cx} ${cy})"
        style="cursor:pointer;"
        data-open-cat="${escapeHtml(c.category)}"
        data-tip="${tip}"/>`;
      offset += frac * circ;
    });
    dSvg += `<text x="${cx}" y="${cy - 5}" text-anchor="middle" fill="#5A627A" font-size="9.5" font-weight="700">TOTAL SPENT</text>`;
    dSvg += `<text x="${cx}" y="${cy + 13}" text-anchor="middle" fill="#020930" font-family="JetBrains Mono, monospace" font-size="13" font-weight="700">${escapeHtml(comp.main)}</text>`;
    dSvg += "</svg>";
    donutStage.innerHTML = dSvg;
    bindTooltips(donutStage);

    [barStage, donutStage].forEach((root) => {
      root.querySelectorAll("[data-open-cat]").forEach((el) => {
        el.addEventListener("click", () => openCategoryModal(el.getAttribute("data-open-cat")));
      });
    });

    // Dynamic plain-English takeaways from the uploaded CSV
    const top = cats[0];
    const mostFreq = cats.slice().sort((a, b) => b.count - a.count)[0];
    const peakM = STATE.computed.peakMonth;
    takeaways.innerHTML = `
      <div class="takeaway-item highlight">
        <b>Biggest expense:</b> ${escapeHtml(top.category)} accounts for <b>${top.share.toFixed(1)}%</b> (${escapeHtml(fmtMoney(top.total))}) of everything you spent.
      </div>
      <div class="takeaway-item">
        <b>Most frequent purchases:</b> You logged <b>${mostFreq.count}</b> entries in ${escapeHtml(mostFreq.category)}, averaging <b>${escapeHtml(fmtMoney(mostFreq.avg, true))}</b> each.
      </div>
      <div class="takeaway-item">
        <b>Highest spending month:</b> Monthly spending peaked in <b>${escapeHtml(peakM.year_month)}</b> at <b>${escapeHtml(fmtMoney(peakM.expense))}</b>.
      </div>
    `;
  }

  // ── Chart 3: Future Spending Forecast & Plain-English Explanation ────────
  function renderForecastSection() {
    const stage = document.getElementById("forecastChartStage");
    const list = document.getElementById("forecastScheduleList");
    const summary = document.getElementById("forecastPlainSummary");
    const fm = STATE.computed.forecastModel;

    if (!fm) {
      stage.innerHTML =
        '<div style="padding:48px;text-align:center;color:var(--muted);">At least 2 months of spending history are needed to project future months. Try selecting "All Time" above.</div>';
      list.innerHTML = '<div style="color:var(--muted);font-size:0.83rem;">Upload or select multiple months of data to view monthly estimates.</div>';
      summary.textContent = "Once your view spans at least two months, ExpenseWise calculates your overall monthly trend and estimates upcoming months automatically.";
      return;
    }

    const hist = fm.historical;
    const fcast = fm.upcoming;
    const totalPts = hist.length + fcast.length;

    const W = 940, H = 285;
    const pad = { l: 78, r: 26, t: 20, b: 42 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;

    const maxY =
      Math.max(
        ...hist.map((h) => Math.max(h.actual, h.trend)),
        ...fcast.map((f) => f.high)
      ) * 1.14 || 1000;
    const xOf = (i) => pad.l + (i / Math.max(1, totalPts - 1)) * pw;
    const yOf = (v) => pad.t + ph - (v / maxY) * ph;

    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Future Spending Forecast">`;
    for (let i = 0; i <= 4; i++) {
      const val = (maxY * i) / 4;
      const y = yOf(val);
      svg += `<line x1="${pad.l}" y1="${y.toFixed(1)}" x2="${W - pad.r}" y2="${y.toFixed(1)}" stroke="rgba(2,9,48,0.065)" stroke-width="1"/>`;
      svg += `<text x="${pad.l - 10}" y="${(y + 4).toFixed(1)}" text-anchor="end" fill="#5A627A" font-family="JetBrains Mono, monospace" font-size="10.5">${escapeHtml(fmtAxisTick(val))}</text>`;
    }

    // Expected range cone around forecast
    const lastIdx = hist.length - 1;
    const lastTrend = hist[lastIdx].trend;
    const upper = [`${xOf(lastIdx).toFixed(1)},${yOf(lastTrend).toFixed(1)}`];
    const lower = [`${xOf(lastIdx).toFixed(1)},${yOf(lastTrend).toFixed(1)}`];
    fcast.forEach((f, idx) => {
      const fx = xOf(hist.length + idx);
      upper.push(`${fx.toFixed(1)},${yOf(f.high).toFixed(1)}`);
      lower.unshift(`${fx.toFixed(1)},${yOf(f.low).toFixed(1)}`);
    });
    svg += `<polygon points="${upper.concat(lower).join(" ")}" fill="rgba(255,90,31,0.15)"/>`;

    // Overall trend dashed line
    const trendPts = hist.map((h, i) => `${xOf(i).toFixed(1)},${yOf(h.trend).toFixed(1)}`).join(" ");
    svg += `<polyline fill="none" stroke="${PALETTE.slate}" stroke-width="2" stroke-dasharray="7,6" points="${trendPts}"/>`;

    // Actual past monthly spending
    const actPts = hist.map((h, i) => `${xOf(i).toFixed(1)},${yOf(h.actual).toFixed(1)}`).join(" ");
    svg += `<polyline fill="none" stroke="${PALETTE.navy}" stroke-width="2.5" points="${actPts}"/>`;
    hist.forEach((h, i) => {
      const tip = escapeHtml(`<b>${h.year_month}</b><br/>Actual Spend: ${fmtMoney(h.actual)}<br/>Trend Line: ${fmtMoney(h.trend)}`);
      svg += `<circle cx="${xOf(i).toFixed(1)}" cy="${yOf(h.actual).toFixed(1)}" r="4.2" fill="${PALETTE.navy}" stroke="#FFF" stroke-width="1.5" data-tip="${tip}"/>`;
    });

    // Future predicted line + glowing diamonds
    const fPts = [`${xOf(lastIdx).toFixed(1)},${yOf(lastTrend).toFixed(1)}`].concat(
      fcast.map((f, idx) => `${xOf(hist.length + idx).toFixed(1)},${yOf(f.predicted).toFixed(1)}`)
    );
    svg += `<polyline fill="none" stroke="${PALETTE.orange}" stroke-width="3" points="${fPts.join(" ")}"/>`;
    fcast.forEach((f, idx) => {
      const cx = xOf(hist.length + idx);
      const cy = yOf(f.predicted);
      const tip = escapeHtml(
        `<b>${f.year_month} (Forecast)</b><br/>Estimated: ${fmtMoney(f.predicted)}<br/>Expected Range: ${fmtMoney(f.low)} – ${fmtMoney(f.high)}`
      );
      svg += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="9.5" fill="rgba(255,90,31,0.22)"/>`;
      svg += `<polygon points="${cx},${cy - 5.5} ${cx + 5.5},${cy} ${cx},${cy + 5.5} ${cx - 5.5},${cy}" fill="${PALETTE.orange}" stroke="#FFF" stroke-width="1.4" data-tip="${tip}"/>`;
    });

    const allLabels = hist.map((h) => h.year_month).concat(fcast.map((f) => f.year_month));
    const step = Math.max(1, Math.ceil(allLabels.length / 10));
    allLabels.forEach((lbl, i) => {
      if (i % step === 0 || i === allLabels.length - 1) {
        const isF = i >= hist.length;
        svg += `<text x="${xOf(i).toFixed(1)}" y="${H - 14}" text-anchor="middle" fill="${isF ? PALETTE.orange : "#5A627A"}" font-family="JetBrains Mono, monospace" font-size="10" font-weight="${isF ? "700" : "500"}">${lbl}</text>`;
      }
    });

    svg += "</svg>";
    stage.innerHTML = svg;
    bindTooltips(stage);

    list.innerHTML = fcast
      .map(
        (f) => `<div class="forecast-row">
          <span class="mono" style="font-weight:800;color:var(--navy);">${f.year_month}</span>
          <span class="mono" style="font-weight:700;color:var(--orange);">${escapeHtml(fmtMoney(f.predicted))}</span>
          <span class="mono" style="font-size:0.75rem;color:var(--muted);">Range: ${escapeHtml(fmtMoney(f.low))} – ${escapeHtml(fmtMoney(f.high))}</span>
        </div>`
      )
      .join("");

    const slopeAbs = Math.abs(fm.slope);
    const direction =
      slopeAbs < STATE.computed.avgMonthlyExpense * 0.005
        ? "staying fairly steady"
        : fm.slope > 0
        ? `gradually rising by about <b style="color:var(--navy);">${escapeHtml(fmtMoney(slopeAbs))} per month</b>`
        : `gradually dropping by about <b style="color:var(--pos);">${escapeHtml(fmtMoney(slopeAbs))} per month</b>`;

    summary.innerHTML = `
      <p style="margin-bottom:10px;">
        ExpenseWise fits a straight-line spending trend (Linear Regression) across your <b style="color:var(--navy);">${hist.length} months</b> of history. Right now, your overall monthly spending is ${direction}.
      </p>
      <p style="margin-bottom:10px;">
        ${
          fm.testedOnRecent
            ? `To check accuracy fairly, we tested the prediction on your most recent months—estimates were typically within <b style="color:var(--navy);">±${escapeHtml(fmtMoney(fm.mae))}</b> of actual spending.`
            : `Across your historical months, the trend line stays within an average margin of <b style="color:var(--navy);">±${escapeHtml(fmtMoney(fm.mae))}</b>.`
        }
      </p>
      <div class="mono" style="font-size:0.75rem;background:var(--moon);padding:8px 11px;border-radius:8px;color:var(--navy);">
        Average Error Margin (MAE): ±${escapeHtml(fmtMoney(fm.mae))}
      </div>
    `;
  }

  // ── Page Navigation Controller (Separate Pages) ──────────────────────────
  const PAGE_ORDER = ["overview", "categories", "forecast", "cleanup", "outliers", "transactions", "team"];

  function switchToPage(pageName) {
    if (!PAGE_ORDER.includes(pageName)) pageName = "overview";
    STATE.activePage = pageName;

    document.querySelectorAll(".app-page").forEach((sec) => {
      sec.classList.toggle("active-page", sec.getAttribute("data-page") === pageName);
    });
    document.querySelectorAll("[data-page-btn]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-page-btn") === pageName);
    });

    const filterBar = document.getElementById("globalFilterBar");
    if (filterBar) {
      filterBar.style.display =
        pageName === "cleanup" || pageName === "outliers" || pageName === "team" ? "none" : "";
    }

    const idx = PAGE_ORDER.indexOf(pageName);
    const pct = (((idx + 1) / PAGE_ORDER.length) * 100).toFixed(1);
    document.getElementById("scrollProgressBar").style.width = pct + "%";
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  // ── Page 5: Dedicated Outlier Detection & Handling Page ──────────────────
  function renderOutliersPage() {
    const oa = STATE.outlierAnalysis;
    if (!oa) return;

    const share = oa.rowsChecked ? (oa.outliersDetected / oa.rowsChecked) * 100 : 0;
    document.getElementById("outKpiCount").textContent = oa.outliersDetected.toLocaleString("en-US");
    document.getElementById("outKpiShare").textContent = `${share.toFixed(2)}% of ${oa.rowsChecked.toLocaleString("en-US")} records`;
    document.getElementById("outKpiDir").textContent = `${oa.highOutliers} high · ${oa.lowOutliers} low`;

    const modeLabels = { remove: "Removed", cap: "Capped", off: "Kept All" };
    document.getElementById("outKpiMode").textContent = modeLabels[oa.method] || "Removed";
    document.getElementById("outKpiGroups").textContent = `${oa.groupsEvaluated} categories evaluated`;
    document.getElementById("outKpiRule").textContent = `${oa.multiplier}× IQR per category`;

    const adjComp = fmtCompact(oa.amountAdjusted);
    document.getElementById("outKpiAdjusted").textContent = oa.method === "off" ? fmtMoney(0) : adjComp.main;
    document.getElementById("outKpiAdjustedNote").textContent =
      oa.method === "remove"
        ? "Excluded from monthly totals"
        : oa.method === "cap"
        ? "Clipped to category limits"
        : "Detection only (no changes)";
    document.getElementById("outKpiRemaining").textContent =
      `${STATE.handledTransactions.length.toLocaleString("en-US")} rows active`;

    const deltaBadge = document.getElementById("outKpiMaeDelta");
    if (oa.maeBefore !== null && oa.maeAfter !== null) {
      const afterComp = fmtCompact(oa.maeAfter);
      document.getElementById("outKpiMaeAfter").textContent = `±${afterComp.main}`;
      document.getElementById("outKpiMaeBefore").textContent = `Without handling: ±${fmtCompact(oa.maeBefore).main}`;
      const pctChange = oa.maeBefore > 0 ? ((oa.maeAfter - oa.maeBefore) / oa.maeBefore) * 100 : 0;
      if (oa.outliersDetected === 0 || oa.method === "off") {
        deltaBadge.textContent = "No change";
        deltaBadge.className = "badge neutral";
      } else {
        deltaBadge.textContent = `${pctChange <= 0 ? "" : "+"}${pctChange.toFixed(1)}% MAE`;
        deltaBadge.className = "badge " + (pctChange <= 0 ? "pos" : "neg");
      }
    } else {
      document.getElementById("outKpiMaeAfter").textContent = "Need 3+ Mos";
      document.getElementById("outKpiMaeBefore").textContent = "Multi-month history required";
      deltaBadge.textContent = "N/A";
      deltaBadge.className = "badge neutral";
    }

    // Log-scale Strip Chart by top expense categories
    const stripStage = document.getElementById("outlierStripStage");
    const expenseFences = oa.fences.filter((f) => f.txType === "Expense").slice(0, 7);
    if (!expenseFences.length) {
      stripStage.innerHTML =
        '<div style="padding:40px;text-align:center;color:var(--muted);">No expense category has at least 8 transactions to compute IQR fences.</div>';
    } else {
      const catNames = expenseFences.map((f) => f.category);
      const relevant = STATE.transactions.filter(
        (t) => t.transaction_type === "Expense" && catNames.includes(t.category) && t.amount > 0
      );
      const minLog = Math.log10(Math.max(1, Math.min(...relevant.map((t) => t.amount))));
      const maxLog = Math.log10(
        Math.max(
          ...relevant.map((t) => t.amount),
          ...expenseFences.map((f) => f.upper)
        )
      );
      const logSpan = Math.max(0.5, maxLog - minLog);

      const rowH = 40;
      const W = 920;
      const H = catNames.length * rowH + 46;
      const padL = 136, padR = 26, padT = 12, padB = 34;
      const pw = W - padL - padR;
      const xOf = (val) => padL + ((Math.log10(Math.max(1, val)) - minLog) / logSpan) * pw;

      let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Category Outlier Strip Chart">`;
      for (let tIdx = 0; tIdx <= 4; tIdx++) {
        const lg = minLog + (logSpan * tIdx) / 4;
        const val = Math.pow(10, lg);
        const x = padL + (pw * tIdx) / 4;
        svg += `<line x1="${x.toFixed(1)}" y1="${padT}" x2="${x.toFixed(1)}" y2="${H - padB}" stroke="rgba(2,9,48,0.06)" stroke-width="1"/>`;
        svg += `<text x="${x.toFixed(1)}" y="${H - 12}" text-anchor="middle" fill="#5A627A" font-family="JetBrains Mono, monospace" font-size="10">${escapeHtml(fmtAxisTick(val))}</text>`;
      }

      expenseFences.forEach((f, idx) => {
        const cy = padT + idx * rowH + rowH / 2;
        const label = f.category.length > 16 ? f.category.slice(0, 15) + "…" : f.category;
        svg += `<line x1="${padL}" y1="${cy}" x2="${W - padR}" y2="${cy}" stroke="rgba(2,9,48,0.05)" stroke-width="1"/>`;
        svg += `<text x="${padL - 12}" y="${cy + 4}" text-anchor="end" fill="#020930" font-size="11.5" font-weight="700">${escapeHtml(label)}</text>`;

        // Draw sampled normal dots (capped at 60 per category for crisp SVG performance) + all outlier dots
        const catRows = relevant.filter((t) => t.category === f.category);
        const normals = catRows.filter((t) => t.amount <= f.upper && t.amount >= f.lower);
        const outliers = catRows.filter((t) => t.amount > f.upper || t.amount < f.lower);
        const stepN = Math.max(1, Math.ceil(normals.length / 60));
        for (let j = 0; j < normals.length; j += stepN) {
          const tx = normals[j];
          const cx = xOf(tx.amount);
          const tip = escapeHtml(`<b>${tx.category}</b><br/>${tx.transaction_date}: ${fmtMoney(tx.amount, true)}`);
          svg += `<circle cx="${cx.toFixed(1)}" cy="${cy}" r="3.4" fill="${PALETTE.navy}" fill-opacity="0.32" data-tip="${tip}"/>`;
        }
        const fx = xOf(f.upper);
        const fTip = escapeHtml(`<b>${f.category} Upper Limit</b><br/>Median: ${fmtMoney(f.median, true)}<br/>Limit: ${fmtMoney(f.upper, true)}`);
        svg += `<line x1="${fx.toFixed(1)}" y1="${cy - 12}" x2="${fx.toFixed(1)}" y2="${cy + 12}" stroke="#5A627A" stroke-width="2.4" data-tip="${fTip}"/>`;

        outliers.slice(0, 80).forEach((tx) => {
          const cx = xOf(tx.amount);
          const tip = escapeHtml(`<b>Outlier · ${tx.category}</b><br/>${tx.transaction_date}: ${fmtMoney(tx.amount, true)}<br/>Limit: ${fmtMoney(f.upper, true)}`);
          svg += `<circle cx="${cx.toFixed(1)}" cy="${cy}" r="5.2" fill="${PALETTE.orange}" stroke="#FFFFFF" stroke-width="1.2" data-tip="${tip}"/>`;
        });
      });

      svg += "</svg>";
      stripStage.innerHTML = svg;
      bindTooltips(stripStage);
    }

    // Category Fences table
    const fBody = document.getElementById("outlierFencesBody");
    fBody.innerHTML = oa.fences.length
      ? oa.fences
          .map(
            (f) => `<tr>
              <td style="font-weight:700;">${escapeHtml(f.category)} <span style="font-size:0.71rem;color:var(--muted);">(${f.txType})</span></td>
              <td class="mono" style="text-align:right;">${escapeHtml(fmtMoney(f.median, true))}</td>
              <td class="mono" style="text-align:right;">${escapeHtml(fmtMoney(f.upper, true))}</td>
              <td class="mono" style="text-align:right;font-weight:700;color:${f.flagged > 0 ? "var(--orange)" : "var(--muted)"};">${f.flagged}</td>
            </tr>`
          )
          .join("")
      : '<tr><td colspan="4" style="text-align:center;padding:24px;color:var(--muted);">Not enough rows per category yet.</td></tr>';

    // Flagged Outlier Transactions table
    const rBody = document.getElementById("outlierRowsBody");
    const actionLabel = oa.method === "remove" ? "Removed" : oa.method === "cap" ? "Capped" : "Flagged";
    const actionTone = oa.method === "remove" ? "neg" : oa.method === "cap" ? "orange" : "neutral";
    rBody.innerHTML = oa.flaggedRows.length
      ? oa.flaggedRows
          .slice(0, 120)
          .map(
            (r) => `<tr>
              <td class="mono">${escapeHtml(r.transaction_date)}</td>
              <td style="font-weight:700;">${escapeHtml(r.category)}</td>
              <td class="mono" style="text-align:right;font-weight:700;">${escapeHtml(fmtMoney(r.originalAmount, true))}</td>
              <td class="mono" style="text-align:right;color:var(--muted);">${escapeHtml(fmtMoney(r.fenceLimit, true))}</td>
              <td><span class="badge ${actionTone}" style="margin:0;">${actionLabel}</span></td>
            </tr>`
          )
          .join("")
      : '<tr><td colspan="5" style="text-align:center;padding:24px;color:var(--pos);font-weight:600;">No extreme outliers detected in this dataset.</td></tr>';
  }

  // ── Page 4: Data Cleanup & Page 5: Transactions Table ────────────────────
  function renderCleanupPage() {
    const rep = STATE.cleanupReport;
    const grid = document.getElementById("cleanupKpiGrid");
    if (grid && rep) {
      const items = [
        { label: "Original CSV Rows", val: rep.initialRows.toLocaleString("en-US"), cls: "top-navy" },
        { label: "Duplicates Removed", val: rep.duplicatesRemoved.toLocaleString("en-US"), cls: "top-navy" },
        { label: "Incomplete Skipped", val: rep.invalidDropped.toLocaleString("en-US"), cls: "top-navy" },
        { label: "Categories Tidied", val: (rep.categoriesTidied + rep.missingFilled).toLocaleString("en-US"), cls: "top-navy" },
        { label: "Clean Records Ready", val: STATE.transactions.length.toLocaleString("en-US"), cls: "top-orange" },
      ];
      grid.innerHTML = items
        .map(
          (it) => `<article class="card ${it.cls}" style="padding:16px 18px;">
            <div class="kpi-label">${it.label}</div>
            <div class="kpi-figure">${it.val}</div>
          </article>`
        )
        .join("");
    }

    const preview = document.getElementById("cleanupSamplePreview");
    if (preview) {
      preview.innerHTML = STATE.transactions
        .slice(-5)
        .reverse()
        .map(
          (t) => `<div class="forecast-row">
            <span class="mono" style="font-size:0.77rem;color:var(--muted);">${escapeHtml(t.transaction_date)}</span>
            <span style="font-weight:700;color:var(--navy);">${escapeHtml(t.category)}</span>
            <span class="mono" style="font-weight:700;color:${t.transaction_type === "Income" ? "var(--pos)" : "var(--navy)"};">${escapeHtml(fmtMoney(t.amount, true))}</span>
          </div>`
        )
        .join("");
    }
  }

  function renderTransactionsSection() {
    renderCleanupPage();

    const q = STATE.txSearch.trim().toLowerCase();
    const rows = STATE.computed.filtered
      .filter((t) => {
        if (STATE.txTypeFilter !== "All" && t.transaction_type !== STATE.txTypeFilter) return false;
        if (q) {
          const hay = `${t.category} ${t.description} ${t.payment_method} ${t.transaction_date}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      })
      .slice()
      .reverse()
      .slice(0, 200);

    const tbody = document.getElementById("txTableBody");
    tbody.innerHTML = rows.length
      ? rows
          .map(
            (t) => `<tr data-row-cat="${escapeHtml(t.category)}" data-row-type="${t.transaction_type}">
              <td class="mono">${escapeHtml(t.transaction_date)}</td>
              <td><span class="badge ${t.transaction_type === "Income" ? "pos" : "neutral"}" style="margin:0;">${t.transaction_type}</span></td>
              <td style="font-weight:700;">${escapeHtml(t.category)}</td>
              <td>${escapeHtml(t.description)}</td>
              <td>${escapeHtml(t.payment_method)}</td>
              <td class="mono" style="text-align:right;font-weight:700;">${escapeHtml(fmtMoney(t.amount, true))}</td>
            </tr>`
          )
          .join("")
      : '<tr><td colspan="6" style="text-align:center;padding:28px;color:var(--muted);">No transactions match your search.</td></tr>';

    tbody.querySelectorAll("[data-row-cat]").forEach((tr) => {
      tr.addEventListener("click", () => {
        if (tr.getAttribute("data-row-type") === "Expense") {
          openCategoryModal(tr.getAttribute("data-row-cat"));
        }
      });
    });
  }

  // ── Master Refresh ───────────────────────────────────────────────────────
  function refreshDashboard() {
    computeAnalytics();
    const c = STATE.computed;

    document.getElementById("budgetGoalLabel").textContent = fmtMoney(STATE.budgetGoal);
    document.getElementById("overviewSubtitle").textContent = c.monthly.length
      ? `${c.monthly[0].year_month} to ${c.monthly[c.monthly.length - 1].year_month} · ${c.filtered.length.toLocaleString("en-US")} transactions across ${c.monthly.length} months`
      : "No matching records";

    // Smart KPI Cards (adapts cleanly if CSV has Income vs Expenses-only)
    const expComp = fmtCompact(c.totalExpense);
    document.getElementById("kpi2Value").textContent = expComp.main;
    document.getElementById("kpi2Note").textContent =
      expComp.exact || `${c.filtered.filter((t) => t.transaction_type === "Expense").length.toLocaleString("en-US")} expense entries`;
    document.getElementById("kpi2Badge").textContent = `Avg ${fmtMoney(c.avgMonthlyExpense)} / mo`;

    if (c.hasIncome) {
      const incComp = fmtCompact(c.totalIncome);
      const netComp = fmtCompact(c.netSaved);
      const rate = c.totalIncome > 0 ? (c.netSaved / c.totalIncome) * 100 : 0;

      document.getElementById("kpi1Label").textContent = "Total Income";
      document.getElementById("kpi1Value").textContent = incComp.main;
      document.getElementById("kpi1Note").textContent = incComp.exact || "Recorded inflows";
      document.getElementById("kpi1Badge").textContent = `Avg ${fmtMoney(c.avgMonthlyIncome)} / mo`;
      document.getElementById("kpi1Badge").className = "badge pos";

      document.getElementById("kpi3Label").textContent = c.netSaved >= 0 ? "Net Saved" : "Net Shortfall";
      document.getElementById("kpi3Value").textContent = netComp.main;
      document.getElementById("kpi3Note").textContent = netComp.exact || "Income minus spending";
      const b3 = document.getElementById("kpi3Badge");
      b3.textContent = `${rate >= 0 ? "+" : ""}${rate.toFixed(1)}% savings rate`;
      b3.className = "badge " + (c.netSaved >= 0 ? "pos" : "neg");
    } else {
      const avgComp = fmtCompact(c.avgMonthlyExpense);
      const peakComp = fmtCompact(c.peakMonth.expense);

      document.getElementById("kpi1Label").textContent = "Average Monthly Spend";
      document.getElementById("kpi1Value").textContent = avgComp.main;
      document.getElementById("kpi1Note").textContent = "Expenses-only CSV detected";
      document.getElementById("kpi1Badge").textContent = `Across ${c.monthly.length} months`;
      document.getElementById("kpi1Badge").className = "badge neutral";

      document.getElementById("kpi3Label").textContent = "Highest Spending Month";
      document.getElementById("kpi3Value").textContent = peakComp.main;
      document.getElementById("kpi3Note").textContent = `Recorded in ${c.peakMonth.year_month}`;
      const b3 = document.getElementById("kpi3Badge");
      b3.textContent = c.categories[0] ? `Top: ${c.categories[0].category}` : "Peak Period";
      b3.className = "badge neutral";
    }

    if (c.forecastModel) {
      const fm = c.forecastModel;
      const nextComp = fmtCompact(fm.next.predicted);
      document.getElementById("kpi4Label").textContent = `Next Month (${fm.next.year_month})`;
      document.getElementById("kpi4Value").textContent = nextComp.main;
      document.getElementById("kpi4Note").textContent =
        c.categories[0] ? `Top category: ${c.categories[0].category}` : "Predicted from monthly trend";
      document.getElementById("kpi4Badge").textContent = `Margin ± ${fmtMoney(fm.mae)}`;
    } else {
      document.getElementById("kpi4Label").textContent = "Next Month Estimate";
      document.getElementById("kpi4Value").textContent = "Need 2+ Mos";
      document.getElementById("kpi4Note").textContent = "Requires multi-month data";
      document.getElementById("kpi4Badge").textContent = "Forecast";
    }

    renderCashflowChart();
    renderCategorySection();
    renderForecastSection();
    renderOutliersPage();
    renderTransactionsSection();
  }

  // ── Category Quick-View Modal & CSV Download ─────────────────────────────
  function openCategoryModal(categoryName) {
    const cat = STATE.computed.categories.find((c) => c.category === categoryName);
    if (!cat) return;
    const modal = document.getElementById("categoryModal");
    const box = document.getElementById("categoryModalContent");

    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
        <div>
          <div style="font-size:0.72rem;font-weight:800;text-transform:uppercase;letter-spacing:0.06em;color:var(--orange);">Category Details</div>
          <h3 style="font-size:1.3rem;font-weight:800;">${escapeHtml(cat.category)}</h3>
        </div>
        <button type="button" class="secondary-btn" id="closeCatModalBtn">&times; Close</button>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;margin-bottom:16px;">
        <div style="background:var(--moon);padding:12px;border-radius:10px;">
          <div class="kpi-label">Total Spent</div>
          <div class="mono" style="font-weight:800;font-size:1.05rem;">${escapeHtml(fmtMoney(cat.total))}</div>
        </div>
        <div style="background:var(--moon);padding:12px;border-radius:10px;">
          <div class="kpi-label">Share</div>
          <div class="mono" style="font-weight:800;font-size:1.05rem;">${cat.share.toFixed(1)}%</div>
        </div>
        <div style="background:var(--moon);padding:12px;border-radius:10px;">
          <div class="kpi-label">Avg Purchase</div>
          <div class="mono" style="font-weight:800;font-size:1.05rem;">${escapeHtml(fmtMoney(cat.avg, true))}</div>
        </div>
      </div>
      <p style="font-size:0.83rem;color:var(--muted);line-height:1.55;">
        You have <b>${cat.count}</b> transactions in ${escapeHtml(cat.category)}. Cutting this category by 10% would free up roughly <b>${escapeHtml(fmtMoney(cat.total * 0.1))}</b> across this period.
      </p>
    `;
    modal.classList.add("open");
    document.getElementById("closeCatModalBtn").onclick = () => modal.classList.remove("open");
  }

  function downloadCleanedCsv() {
    const rows = STATE.computed ? STATE.computed.filtered : STATE.transactions;
    if (!rows.length) return;
    const header = "transaction_date,transaction_type,category,description,amount,payment_method\n";
    const body = rows
      .map((r) =>
        [
          r.transaction_date,
          r.transaction_type,
          `"${String(r.category).replace(/"/g, '""')}"`,
          `"${String(r.description).replace(/"/g, '""')}"`,
          r.amount,
          `"${String(r.payment_method).replace(/"/g, '""')}"`,
        ].join(",")
      )
      .join("\n");
    const blob = new Blob([header + body], { type: "text/csv;charset=utf-8;" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "expensewise_cleaned.csv";
    a.click();
    showToast(`Downloaded ${rows.length.toLocaleString("en-US")} cleaned transactions`);
  }

  // ── Quick Search (Cmd/Ctrl + K) ──────────────────────────────────────────
  function openQuickSearch() {
    if (!STATE.transactions.length) return;
    const modal = document.getElementById("quickSearchModal");
    const input = document.getElementById("quickSearchInput");
    const list = document.getElementById("quickSearchList");

    const actions = [
      { label: "Switch to Page 1: Overview", run: () => switchToPage("overview") },
      { label: "Switch to Page 2: Categories", run: () => switchToPage("categories") },
      { label: "Switch to Page 3: Spending Forecast", run: () => switchToPage("forecast") },
      { label: "Switch to Page 4: Data Cleanup", run: () => switchToPage("cleanup") },
      { label: "Switch to Page 5: Outlier Detection", run: () => switchToPage("outliers") },
      { label: "Switch to Page 6: Transactions", run: () => switchToPage("transactions") },
      { label: "Switch to Team Page", run: () => switchToPage("team") },
      { label: "Add a New Transaction", run: () => openAddDrawer() },
      { label: "Download Cleaned CSV", run: () => downloadCleanedCsv() },
      { label: "Reset All Filters", run: () => {
        STATE.selectedPeriod = "ALL";
        STATE.selectedCategories = new Set(STATE.transactions.filter((t) => t.transaction_type === "Expense").map((t) => t.category));
        renderFilterControls();
        refreshDashboard();
      }},
    ];
    STATE.computed.categories.slice(0, 6).forEach((c) => {
      actions.push({
        label: `Filter to only ${c.category}`,
        run: () => {
          STATE.selectedCategories = new Set([c.category]);
          renderFilterControls();
          refreshDashboard();
        },
      });
    });

    const renderList = (q = "") => {
      const ql = q.trim().toLowerCase();
      list.innerHTML = actions
        .filter((a) => !ql || a.label.toLowerCase().includes(ql))
        .map(
          (a) =>
            `<button type="button" class="secondary-btn" style="justify-content:flex-start;border:none;text-align:left;padding:9px 11px;" data-act="${actions.indexOf(a)}">${escapeHtml(a.label)}</button>`
        )
        .join("");
      list.querySelectorAll("[data-act]").forEach((b) => {
        b.addEventListener("click", () => {
          modal.classList.remove("open");
          actions[Number(b.getAttribute("data-act"))]?.run();
        });
      });
    };

    modal.classList.add("open");
    input.value = "";
    renderList("");
    setTimeout(() => input.focus(), 40);
    input.oninput = () => renderList(input.value);
  }

  function openAddDrawer() {
    document.getElementById("drawerBackdrop").classList.add("open");
    document.getElementById("addEntryDrawer").classList.add("open");
  }
  function closeAddDrawer() {
    document.getElementById("drawerBackdrop").classList.remove("open");
    document.getElementById("addEntryDrawer").classList.remove("open");
  }

  // ── Event Listeners ──────────────────────────────────────────────────────
  function bindEvents() {
    const dropzone = document.getElementById("csvDropzone");
    const gateInput = document.getElementById("gateCsvInput");
    const headerInput = document.getElementById("headerCsvInput");

    gateInput.addEventListener("change", (e) => handleCsvFile(e.target.files[0]));
    headerInput.addEventListener("change", (e) => handleCsvFile(e.target.files[0]));

    ["dragenter", "dragover"].forEach((ev) =>
      dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
      })
    );
    ["dragleave", "drop"].forEach((ev) =>
      dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
        if (ev === "drop" && e.dataTransfer?.files?.[0]) {
          handleCsvFile(e.dataTransfer.files[0]);
        }
      })
    );

    document.getElementById("confirmMappingBtn").addEventListener("click", () => {
      if (!STATE.rawGrid) return;
      const mapping = {
        dateIdx: Number(document.getElementById("mapDateCol").value),
        amountIdx: Number(document.getElementById("mapAmountCol").value),
        categoryIdx: Number(document.getElementById("mapCategoryCol").value),
        typeIdx: Number(document.getElementById("mapTypeCol").value),
        debitIdx: -1,
        creditIdx: -1,
        methodIdx: -1,
        descIdx: -1,
      };
      ingestMappedCsv(STATE.rawGrid, mapping, STATE.pendingFileName);
    });

    document.getElementById("headerCurrencySelect").addEventListener("change", (e) => {
      STATE.currency = e.target.value;
      refreshDashboard();
    });

    document.getElementById("resetCategoriesBtn").addEventListener("click", () => {
      STATE.selectedCategories = new Set(
        STATE.transactions.filter((t) => t.transaction_type === "Expense").map((t) => t.category)
      );
      renderFilterControls();
      refreshDashboard();
    });

    document.getElementById("budgetGoalSlider").addEventListener("input", (e) => {
      STATE.budgetGoal = Number(e.target.value);
      document.getElementById("budgetGoalLabel").textContent = fmtMoney(STATE.budgetGoal);
      renderCashflowChart();
    });

    document.querySelectorAll("#cashflowModeToggle .seg-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#cashflowModeToggle .seg-item").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        STATE.cashflowMode = btn.getAttribute("data-mode");
        renderCashflowChart();
      });
    });

    document.getElementById("forecastMonthsSlider").addEventListener("input", (e) => {
      STATE.forecastHorizon = Number(e.target.value);
      document.getElementById("forecastMonthsLabel").textContent =
        STATE.forecastHorizon === 1 ? "1 Month" : `${STATE.forecastHorizon} Months`;
      refreshDashboard();
    });

    document.querySelectorAll("#txTypeToggle .seg-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#txTypeToggle .seg-item").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        STATE.txTypeFilter = btn.getAttribute("data-type");
        renderTransactionsSection();
      });
    });

    document.getElementById("txSearchInput").addEventListener("input", (e) => {
      STATE.txSearch = e.target.value;
      renderTransactionsSection();
    });

    document.getElementById("downloadCleanedCsvBtn").addEventListener("click", downloadCleanedCsv);
    document.getElementById("cleanupDownloadBtn").addEventListener("click", downloadCleanedCsv);
    document.getElementById("openQuickSearchBtn").addEventListener("click", openQuickSearch);
    document.getElementById("openAddDrawerBtn").addEventListener("click", openAddDrawer);
    document.getElementById("closeAddDrawerBtn").addEventListener("click", closeAddDrawer);
    document.getElementById("drawerBackdrop").addEventListener("click", closeAddDrawer);

    document.querySelectorAll("[data-page-btn]").forEach((btn) => {
      btn.addEventListener("click", () => switchToPage(btn.getAttribute("data-page-btn")));
    });
    document.querySelectorAll("[data-goto-page]").forEach((btn) => {
      btn.addEventListener("click", () => switchToPage(btn.getAttribute("data-goto-page")));
    });

    document.querySelectorAll("#outlierMethodToggle .seg-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#outlierMethodToggle .seg-item").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        STATE.outlierMethod = btn.getAttribute("data-omethod");
        applyOutlierWorkflow();
        calibrateBudgetSlider();
        document.getElementById("activeFileBadge").textContent =
          `${STATE.fileName} · ${STATE.handledTransactions.length.toLocaleString("en-US")} rows`;
        refreshDashboard();
        showToast(`Outlier handling set to: ${btn.textContent}`);
      });
    });

    document.querySelectorAll("#outlierSensToggle .seg-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#outlierSensToggle .seg-item").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        STATE.outlierMultiplier = Number(btn.getAttribute("data-omult"));
        applyOutlierWorkflow();
        calibrateBudgetSlider();
        document.getElementById("activeFileBadge").textContent =
          `${STATE.fileName} · ${STATE.handledTransactions.length.toLocaleString("en-US")} rows`;
        refreshDashboard();
        showToast(`Outlier sensitivity set to: ${btn.textContent}`);
      });
    });

    document.getElementById("saveEntryBtn").addEventListener("click", () => {
      const txType = document.getElementById("addTypeInput").value;
      const dt = document.getElementById("addDateInput").value;
      const rawCat = document.getElementById("addCategoryInput").value.trim() || (txType === "Income" ? "Income" : "Other");
      const amt = parseFloat(document.getElementById("addAmountInput").value);
      const method = document.getElementById("addMethodInput").value.trim() || "Card";
      const desc = document.getElementById("addDescInput").value.trim() || `${rawCat} entry`;

      if (!dt || isNaN(amt) || amt <= 0) {
        showToast("Please enter a valid date and positive amount.");
        return;
      }

      const cat = txType === "Income" ? rawCat : tidyCategory(rawCat, "Expense", desc).category;
      STATE.transactions.push({
        transaction_date: dt,
        year_month: dt.slice(0, 7),
        year: dt.slice(0, 4),
        category: cat,
        description: desc,
        amount: Math.round(amt * 100) / 100,
        transaction_type: txType,
        payment_method: method,
      });
      STATE.transactions.sort((a, b) => a.transaction_date.localeCompare(b.transaction_date));
      applyOutlierWorkflow();
      if (txType === "Expense") STATE.selectedCategories.add(cat);
      STATE.cleanupReport.finalRows = STATE.transactions.length;
      document.getElementById("activeFileBadge").textContent =
        `${STATE.fileName} · ${STATE.handledTransactions.length.toLocaleString("en-US")} rows`;
      document.getElementById("addAmountInput").value = "";
      document.getElementById("addDescInput").value = "";

      closeAddDrawer();
      renderFilterControls();
      refreshDashboard();
      showToast(`Added ${fmtMoney(amt, true)} (${cat})`);
    });

    ["categoryModal", "quickSearchModal"].forEach((id) => {
      const m = document.getElementById(id);
      m.addEventListener("click", (e) => {
        if (e.target === m) m.classList.remove("open");
      });
    });

    window.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openQuickSearch();
      } else if (e.key === "Escape") {
        document.getElementById("categoryModal").classList.remove("open");
        document.getElementById("quickSearchModal").classList.remove("open");
        closeAddDrawer();
      }
    });

    window.addEventListener(
      "scroll",
      () => {
        const st = window.scrollY || document.documentElement.scrollTop;
        document.getElementById("topHeader").classList.toggle("scrolled", st > 12);
      },
      { passive: true }
    );
  }

  bindEvents();
})();
