# RetailIQ — Campus Placement Interview Preparation Guide

## 1. Elevator Pitch (30 Seconds)
> "I built **RetailIQ**, an end-to-end retail business intelligence and decision-support platform. It ingests real Superstore or custom CSV/Excel data, enforces a unified metric layer, runs embedded DuckDB SQL analytics, statistical hypothesis tests, chronological sales forecasting, and leakage-free order loss-risk ML—exposed through a FastAPI backend and a React + TypeScript dashboard."

## 2. Why Each Technology Was Chosen
- **DuckDB:** Columnar, in-process OLAP engine ideal for fast analytical aggregations, CTEs, and window functions without external database server overhead.
- **FastAPI + Pydantic:** Automatic OpenAPI schema validation, clean modular REST APIs, and async file uploads.
- **React + TypeScript + Tailwind + Recharts:** Type-safe enterprise dashboard with responsive dark/light UI and interactive drill-downs.
- **Scikit-learn + Statsmodels + SciPy:** Industry-standard statistical testing, Holt-Winters time-series forecasting, and reproducible ML pipelines.
- **Google Gemini SDK (Optional):** Grounded natural-language explanation over pre-computed, PII-free aggregated metrics, with a deterministic fallback when no API key is set.

## 3. Key Analytical & ML Talking Points
- **Weighted vs. Unweighted Margin:** Averaging per-row margins distorts business profitability because small orders weigh as much as large orders. RetailIQ always uses `SUM(Profit) / SUM(Sales) * 100` for business KPIs.
- **Chronological Splits vs. Random Splits:** Random train/test splits leak future seasonal/pricing regimes into past predictions. Both Forecasting and Loss-Risk ML use chronological splits.
- **Target Leakage Prevention:** `Profit` and `Profit_Margin` are excluded from the Loss-Risk classifier because they are only known *after* the order closes.
- **SQL Sandboxing:** User SQL is restricted to single `SELECT`/`WITH` statements with `enable_external_access = false` and a 1,000-row cap.
