# RetailIQ — System Architecture

## Architectural Style
RetailIQ uses a **modular monolith** architecture:
- **Frontend (`frontend/`):** React 19 + TypeScript + Vite + Tailwind CSS + Recharts + Lucide icons.
- **Backend (`backend/app/`):** FastAPI + Pydantic v2 + Pandas + NumPy + DuckDB + SciPy + Statsmodels + Scikit-learn + SHAP + ReportLab.
- **Batch CLI (`retail_sales_analysis.py`):** Preserved standalone CLI script sharing the same metric and data services.

## Layer Responsibilities
1. **Core Layer (`backend/app/core/`):**
   - `config.py`: Environment-based settings (`GEMINI_API_KEY`, upload limits, paths).
   - `metrics.py`: Single source of truth for KPIs, weighted vs. unweighted margins, unique orders, and incomplete-period growth.
2. **Data & Governance Layer (`backend/app/services/data_service.py`):**
   - CSV/Excel ingestion, automatic column alias mapping, schema validation, IQR outlier detection, capability detection, and non-mutating global filtering.
3. **Analytical Engines (`backend/app/analytics/`):**
   - `executive.py`, `customer.py` (RFM + cohorts + Pareto), `product.py` (matrix + market-basket), `pricing.py` (discount bands + what-if simulator), `statistics.py` (hypothesis tests + seasonal decomposition).
4. **Predictive Engines (`backend/app/forecasting/`, `backend/app/ml/`):**
   - Chronological sales forecasting leaderboard (Naive, Seasonal Naive, 3M Moving Average, Holt-Winters ETS, Ridge Lag-Calendar).
   - Leakage-free Order Loss-Risk binary classification (Logistic Regression & Random Forest on chronological 80/20 split).
5. **SQL & AI Layer (`backend/app/database/`, `backend/app/services/ai_analyst.py`):**
   - Sandboxed in-memory DuckDB query engine (`enable_external_access = false`, read-only `SELECT`/`WITH` validation, 1,000-row cap).
   - Grounded AI Business Analyst (passes aggregated metrics only, zero PII, optional Google Gemini SDK with deterministic fallback).
