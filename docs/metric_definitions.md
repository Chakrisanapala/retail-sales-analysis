# RetailIQ — Metric Definitions

All KPIs are computed in `backend/app/core/metrics.py` to guarantee consistency across dashboards, reports, SQL queries, and the AI Business Analyst.

| Metric | Formula | Notes |
|---|---|---|
| **Total Revenue** | `SUM(Sales)` | Gross revenue across filtered line items |
| **Total Profit** | `SUM(Profit)` | Net profit across filtered line items |
| **Weighted Profit Margin (%)** | `(SUM(Profit) / SUM(Sales)) * 100` | Business-level margin weighted by revenue |
| **Mean Line-Item Margin (%)** | `MEAN(Profit / Sales * 100)` (`Sales > 0`) | Unweighted transaction average; never mixed with weighted margin |
| **Unique Orders** | `COUNT(DISTINCT Order_ID)` | Distinct from line-item count (`COUNT(*)`) |
| **Average Order Value (AOV)** | `SUM(Sales) / COUNT(DISTINCT Order_ID)` | Gross revenue per unique order |
| **Period-over-Period Growth (%)** | `(Curr - Prev) / Prev * 100` | Automatically excludes incomplete latest calendar month when full prior months exist |
| **WAPE (%)** | `SUM(\|y - y_hat\|) / SUM(\|y\|) * 100` | Scale-independent forecast accuracy metric |
