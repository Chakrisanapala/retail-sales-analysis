# RetailIQ — Intelligent Retail Analytics & Business Decision Platform

> An end-to-end retail business intelligence, SQL analytics, statistical laboratory, sales forecasting, and order loss-risk machine learning platform built with **FastAPI**, **DuckDB**, **Scikit-learn**, and **React + TypeScript**.

---

## Business Problem

Retail businesses generate thousands of order line items across categories, regions, and discount tiers. Without a unified analytical layer, critical margin leaks—such as aggressive discounting turning high-revenue orders unprofitable—remain hidden, or worse, are distorted by inconsistent KPI definitions. **RetailIQ** transforms raw transactional CSV/Excel data into executive KPIs, behavioral customer segments, statistical hypothesis tests, chronological forecasts, and pre-order loss-risk scores.

---

## Key Features

1. **Executive Overview:** Unified KPIs (`Total Revenue`, `Total Profit`, `Weighted Profit Margin`, `Unique Orders` vs. `Line Items`, `AOV`, `Unique Customers`), incomplete-period-safe MoM growth, category/regional drill-downs, and evidence-based alerts.
2. **Sales Intelligence:** Multi-granularity trends (`Daily`, `Weekly`, `Monthly`, `Quarterly`), calendar seasonality, order-value distribution, and sub-category profitability.
3. **Customer Intelligence:** Transparent rule-based **RFM Segmentation**, **Pareto 80/20** concentration curve, repeat-purchase metrics, and **Quarterly Cohort Retention** matrix.
4. **Product Intelligence:** Revenue/profit rankings, loss-making SKU detection, revenue-vs-margin matrix, discount distribution, and **Market-Basket Co-Occurrence Rules** (`Support`, `Confidence`, `Lift`).
5. **Pricing & Margin Simulator:** Discount-band leakage analysis and an interactive **What-If Pricing & Break-Even Simulator** with documented accounting assumptions.
6. **Statistical Analytics Laboratory:** Descriptive statistics with **95% Confidence Intervals**, Pearson & Spearman correlations, **Welch's t-test / Mann-Whitney U**, **Kruskal-Wallis H-tests** with effect sizes, and **12-month Seasonal Decomposition**.
7. **Sales Forecasting:** Chronological train/test split comparing **Naive**, **Seasonal Naive**, **3-Month Moving Average**, **Holt-Winters Exponential Smoothing**, and **Ridge Lag-Calendar Regression** using `MAE`, `RMSE`, and `WAPE`.
8. **Order Loss-Risk ML:** Leakage-free binary classification (excluding `Profit`, `Is_Loss`, and margin columns) on a **chronological 80/20 split**, comparing Logistic Regression vs. Random Forest with `ROC-AUC`, `PR-AUC`, `Brier Score`, Permutation Importance, SHAP summary, and live single-order scoring.
9. **Sandboxed DuckDB SQL Workspace:** Schema explorer, 20 saved analytical queries (CTEs, window functions, `LAG`, `DENSE_RANK`, `NTILE`, self-joins), read-only `SELECT`/`WITH` validation, `enable_external_access = false`, 1,000-row cap, and CSV export.
10. **Optional AI Business Analyst:** Grounded evidence architecture using the official `google-genai` SDK (`GEMINI_API_KEY` optional; zero PII sent externally) with a built-in **Deterministic Insights Engine** fallback.
11. **Data Quality & Report Centre:** Missing-value/duplicate/outlier diagnostics, capability detection, and downloadable **CSV**, **multi-sheet Excel (`.xlsx`)**, and **Executive PDF** reports.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS v4, Recharts, Lucide Icons, Vitest |
| **Backend API** | Python 3.13, FastAPI, Pydantic v2, Uvicorn |
| **Data & SQL** | Pandas, NumPy, DuckDB (in-process OLAP), OpenPyXL, ReportLab |
| **Stats & ML** | SciPy, Statsmodels, Scikit-learn, SHAP |
| **AI (Optional)** | Google GenAI SDK (`google-genai`) + Deterministic Fallback |
| **Testing & CI** | Pytest, FastAPI TestClient, Vitest, GitHub Actions |

---

## Architecture

```text
retail-sales-analysis/
├── backend/app/
│   ├── api/routes.py               # FastAPI REST endpoints
│   ├── analytics/                  # Executive, Customer, Product, Pricing, Statistics
│   ├── core/                       # Settings, logging, unified metric definitions
│   ├── database/duckdb_engine.py   # Sandboxed read-only DuckDB workspace & 20 queries
│   ├── forecasting/forecaster.py   # Chronological forecasting & backtesting
│   ├── ml/loss_risk.py             # Leakage-free Loss-Risk ML & inference
│   ├── schemas/models.py           # Pydantic request/response models
│   └── services/                   # Ingestion, quality, AI analyst, CSV/Excel/PDF reports
├── frontend/src/                   # React + TypeScript + Tailwind + Recharts UI
├── data/                           # Dataset directory & attribution (data/README.md)
├── docs/                           # Architecture, data dictionary, metrics, model card, interview guide
├── sql/                            # DuckDB analytical SQL library
├── scripts/                        # Windows setup, dataset downloader, single-command launcher
├── tests/                          # Pytest suite (metrics, SQL safety, ML, forecasting, API)
├── output/retail_dashboard.png     # Static 6-panel Matplotlib dashboard from batch CLI
└── retail_sales_analysis.py        # Preserved & upgraded batch CLI entrypoint
```

See [docs/architecture.md](docs/architecture.md) for detailed component responsibilities.

---

## Dataset & Attribution

- **Primary Dataset:** **Sample - Superstore** (`data/raw/sample_superstore.csv`, fetched locally via `scripts/download_dataset.py`; raw CSV excluded from Git).
- **Origin & Usage Terms:** Created by Tableau (Salesforce) as sample training data for analytics education. Because third-party redistribution terms vary, the raw file is not committed to this repository.
- **Scale & Coverage:** `9,994` transaction line items across `5,009` unique orders and `793` unique customers (`2014-01-03` to `2017-12-30`, USD `$`).
- **Synthetic Demo Mode:** Also includes a clearly labeled `synthetic_demo` generator (`5,000` rows, `seed=42`) for testing/demonstration, strictly separated from real data.

---

## Observed Results (Sample Superstore)

### Core Business KPIs
- **Total Revenue:** `$2,297,200.86` | **Total Profit:** `$286,397.02` | **Weighted Profit Margin:** `12.47%`
- **Unique Orders:** `5,009` (`9,994` line items) | **Average Order Value:** `$458.61` | **Unique Customers:** `793`
- **Key Insight:** `Technology` drives `36.4%` of revenue (`17.4%` weighted margin); `West` leads regionally at `14.94%` weighted margin while `Central` trails at `7.92%`. Line items with `>=30%` discount (`n=1,393`) are unprofitable in `96.8%` of cases.

### Chronological Sales Forecasting (Train: `2014-01`–`2016-12`, Val: `2017-01`–`2017-06`, Test: `2017-07`–`2017-12`)
Model selection is performed strictly on the chronological **validation** window (`val_wape_pct`), and final metrics are reported on the held-out **test** window:

| Model | Val WAPE % | Test MAE | Test RMSE | Test WAPE % |
|---|---|---|---|---|
| **Exponential Smoothing (Selected)** | **21.26%** | **$12,931.84** | **$17,770.03** | **16.29%** |
| Ridge Lag-Calendar | 26.74% | $19,623.10 | $25,085.29 | 24.72% |
| Seasonal Naive | 24.47% | $20,459.89 | $23,430.16 | 25.77% |
| Naive | 126.54% | $28,975.05 | $34,716.72 | 36.50% |
| Moving Average (3M) | 83.80% | $34,796.21 | $41,459.97 | 43.83% |

### Order Loss-Risk ML (`Order_ID`-Grouped Chronological 80/20 Split: `8,042` Train / `1,952` Test)
All line items sharing an `Order_ID` stay strictly on one side of the chronological split, and thresholds are tuned on a chronological validation slice:

| Model | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Brier |
|---|---|---|---|---|---|---|
| **Random Forest** | 0.8135 | **0.8575** | **0.8350** | **0.9846** | **0.9408** | 0.0535 |
| Logistic Regression (Baseline) | **0.8606** | 0.8091 | 0.8341 | 0.9834 | 0.9379 | **0.0523** |

Top permutation importance drivers: `Discount` (`0.2718`), `Sub_Category` (`0.0463`), `Category` (`0.0057`).

---

## Application Screenshots

### Executive Overview
![Executive Overview](docs/screenshots/executive_overview.png)

### Pricing & Margin Simulator
![Pricing & Margin Simulator](docs/screenshots/pricing_simulator.png)

### Sales Forecasting
![Sales Forecasting](docs/screenshots/sales_forecasting.png)

### Sandboxed DuckDB SQL Workspace
![SQL Workspace](docs/screenshots/sql_workspace.png)

### Static CLI Dashboard (`retail_sales_analysis.py`)
![RetailIQ Static Executive Dashboard](output/retail_dashboard.png)

---

## Setup & Execution (Windows)

### 1. One-Command Setup
```powershell
git clone https://github.com/Chakrisanapala/retail-sales-analysis.git
cd retail-sales-analysis
git checkout upgrade/retailiq-platform
.\scripts\setup.ps1
```

### 2. Run the Full-Stack Platform
```powershell
.\scripts\run_app.ps1
```
Then open **http://127.0.0.1:8000** in your browser.

### 3. Run the Batch CLI (Original Script, Upgraded)
```powershell
.\.venv\Scripts\python.exe retail_sales_analysis.py
```

### 4. Optional Gemini Configuration
Copy `.env.example` to `.env` and set `GEMINI_API_KEY` (the entire platform works without it via the deterministic insights engine).

---

## Testing

```powershell
# Backend unit, SQL safety, ML, forecasting & API tests
.\.venv\Scripts\pytest.exe -v

# Frontend unit tests & production TypeScript build
cd frontend
npm test
npm run build
```

---

## Known Limitations & Future Improvements

- **Dataset Scope:** Sample Superstore lacks product unit cost, inventory levels, and marketing spend; pricing simulations reconstruct implied cost as `Sales - Profit`.
- **Future Work:** Multi-user workspace persistence, natural-language-to-SQL with schema-aware guardrails, and automated Playwright E2E checks in GitHub Actions CI.

---

## Supporting Documentation
- [System Architecture](docs/architecture.md)
- [Data Dictionary](docs/data_dictionary.md)
- [Metric Definitions](docs/metric_definitions.md)
- [Loss-Risk Model Card](docs/model_card.md)
- [Campus Placement Interview Guide](docs/interview_guide.md)
