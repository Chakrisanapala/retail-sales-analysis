# RetailIQ Data Directory

## Primary Dataset: Sample Superstore (Public Benchmark)
- **File:** `data/raw/sample_superstore.csv` (downloaded via `scripts/download_dataset.py`)
- **Origin:** Tableau (Salesforce) Sample Superstore training dataset
- **Redistribution Note:** Provided by Tableau for educational and demonstration use; third-party redistribution terms vary, so `data/raw/sample_superstore.csv` is excluded from Git and fetched locally via `scripts/download_dataset.py`.
- **Records:** 9,994 line items across 5,009 unique orders and 793 unique customers
- **Date Coverage:** 2014-01-03 to 2017-12-30
- **Currency:** USD (`$`)
- **Limitations:**
  - Standard benchmark retail dataset for analytics education; not proprietary live enterprise data.
  - Lacks product unit cost, inventory levels, and customer demographics.
  - Negative `Profit` values reflect unprofitable discounted/high-cost line items rather than explicit return flags.

## Synthetic Demo Mode
- Available via the UI dataset selector (`synthetic_demo`) or `python retail_sales_analysis.py --dataset synthetic_demo`.
- Generates 5,000 transactions (2021–2024) with Q4 seasonality and stochastic profit noise (`seed=42`).
- Clearly labeled as **Synthetic Demo** in all dashboards, ML warnings, and reports; never mixed with real benchmark or uploaded data.
