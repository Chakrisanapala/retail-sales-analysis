"""Safe, read-only DuckDB analytical SQL workspace."""

from __future__ import annotations

import logging
import re
import time
from typing import Any

import duckdb
import pandas as pd

logger = logging.getLogger("retailiq.duckdb")

FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|"
    r"COPY|EXPORT|IMPORT|INSTALL|LOAD|PRAGMA|CALL|EXECUTE|PREPARE|"
    r"READ_CSV|READ_CSV_AUTO|READ_PARQUET|READ_JSON|GLOB|LS|SYSTEM|SHELL)\b",
    re.IGNORECASE,
)

SAVED_SQL_QUERIES: list[dict[str, str]] = [
    {
        "id": "kpi_summary",
        "title": "1. Executive KPI Summary (Aggregations)",
        "category": "Aggregations",
        "sql": """SELECT
    COUNT(DISTINCT Order_ID) AS unique_orders,
    COUNT(*) AS line_items,
    ROUND(SUM(Sales), 2) AS total_revenue,
    ROUND(SUM(Profit), 2) AS total_profit,
    ROUND(SUM(Profit) / NULLIF(SUM(Sales), 0) * 100, 2) AS weighted_margin_pct,
    ROUND(SUM(Sales) / NULLIF(COUNT(DISTINCT Order_ID), 0), 2) AS avg_order_value
FROM retail_transactions;""",
    },
    {
        "id": "category_margin",
        "title": "2. Category Revenue & Weighted Margin (GROUP BY)",
        "category": "Category",
        "sql": """SELECT
    Category,
    COUNT(DISTINCT Order_ID) AS orders,
    ROUND(SUM(Sales), 2) AS revenue,
    ROUND(SUM(Profit), 2) AS profit,
    ROUND(SUM(Profit) / NULLIF(SUM(Sales), 0) * 100, 2) AS weighted_margin_pct
FROM retail_transactions
GROUP BY Category
ORDER BY revenue DESC;""",
    },
    {
        "id": "loss_subcategories_having",
        "title": "3. Loss-Making Sub-Categories (HAVING)",
        "category": "Profitability",
        "sql": """SELECT
    Category,
    Sub_Category,
    COUNT(*) AS line_items,
    ROUND(SUM(Sales), 2) AS revenue,
    ROUND(SUM(Profit), 2) AS total_profit,
    ROUND(AVG(Discount) * 100, 1) AS avg_discount_pct
FROM retail_transactions
GROUP BY Category, Sub_Category
HAVING SUM(Profit) < 0
ORDER BY total_profit ASC;""",
    },
    {
        "id": "discount_bands_case",
        "title": "4. Discount Band Margin Leakage (CASE WHEN)",
        "category": "Pricing",
        "sql": """SELECT
    CASE
        WHEN Discount = 0 THEN '0% (Full Price)'
        WHEN Discount <= 0.10 THEN '1-10%'
        WHEN Discount <= 0.20 THEN '11-20%'
        WHEN Discount <= 0.30 THEN '21-30%'
        ELSE '>30%'
    END AS discount_band,
    COUNT(*) AS line_items,
    ROUND(SUM(Sales), 2) AS revenue,
    ROUND(SUM(Profit), 2) AS profit,
    ROUND(SUM(Profit) / NULLIF(SUM(Sales), 0) * 100, 2) AS weighted_margin_pct,
    ROUND(AVG(CASE WHEN Profit < 0 THEN 1.0 ELSE 0.0 END) * 100, 1) AS loss_rate_pct
FROM retail_transactions
GROUP BY 1
ORDER BY weighted_margin_pct DESC;""",
    },
    {
        "id": "monthly_running_total",
        "title": "5. Monthly Revenue & Cumulative Running Total (Window)",
        "category": "Time Series",
        "sql": """WITH monthly AS (
    SELECT
        STRFTIME(Order_Date, '%Y-%m') AS year_month,
        ROUND(SUM(Sales), 2) AS monthly_revenue,
        ROUND(SUM(Profit), 2) AS monthly_profit
    FROM retail_transactions
    GROUP BY 1
)
SELECT
    year_month,
    monthly_revenue,
    monthly_profit,
    ROUND(SUM(monthly_revenue) OVER (ORDER BY year_month), 2) AS cumulative_revenue
FROM monthly
ORDER BY year_month;""",
    },
    {
        "id": "moving_avg_3m",
        "title": "6. 3-Month Moving Average Revenue (Window Frame)",
        "category": "Time Series",
        "sql": """WITH monthly AS (
    SELECT
        STRFTIME(Order_Date, '%Y-%m') AS year_month,
        SUM(Sales) AS revenue
    FROM retail_transactions
    GROUP BY 1
)
SELECT
    year_month,
    ROUND(revenue, 2) AS monthly_revenue,
    ROUND(AVG(revenue) OVER (
        ORDER BY year_month
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 2) AS moving_avg_3m
FROM monthly
ORDER BY year_month;""",
    },
    {
        "id": "yoy_growth",
        "title": "7. Year-over-Year Revenue Growth (LAG Window)",
        "category": "Growth",
        "sql": """WITH yearly AS (
    SELECT
        YEAR(Order_Date) AS sales_year,
        ROUND(SUM(Sales), 2) AS revenue,
        ROUND(SUM(Profit), 2) AS profit
    FROM retail_transactions
    GROUP BY 1
)
SELECT
    sales_year,
    revenue,
    profit,
    LAG(revenue) OVER (ORDER BY sales_year) AS prev_year_revenue,
    ROUND((revenue - LAG(revenue) OVER (ORDER BY sales_year))
        / NULLIF(LAG(revenue) OVER (ORDER BY sales_year), 0) * 100, 2) AS yoy_growth_pct
FROM yearly
ORDER BY sales_year;""",
    },
    {
        "id": "regional_ranking",
        "title": "8. Regional Profit Rank Within Segments (RANK)",
        "category": "Regional",
        "sql": """WITH seg_reg AS (
    SELECT
        Segment,
        Region,
        ROUND(SUM(Sales), 2) AS revenue,
        ROUND(SUM(Profit), 2) AS profit
    FROM retail_transactions
    GROUP BY Segment, Region
)
SELECT
    Segment,
    Region,
    revenue,
    profit,
    RANK() OVER (PARTITION BY Segment ORDER BY profit DESC) AS profit_rank
FROM seg_reg
ORDER BY Segment, profit_rank;""",
    },
    {
        "id": "top_products_per_category",
        "title": "9. Top 3 Products per Category (DENSE_RANK CTE)",
        "category": "Products",
        "sql": """WITH prod_rev AS (
    SELECT
        Category,
        Product_Name,
        ROUND(SUM(Sales), 2) AS revenue,
        ROUND(SUM(Profit), 2) AS profit,
        DENSE_RANK() OVER (PARTITION BY Category ORDER BY SUM(Sales) DESC) AS rnk
    FROM retail_transactions
    GROUP BY Category, Product_Name
)
SELECT Category, rnk, Product_Name, revenue, profit
FROM prod_rev
WHERE rnk <= 3
ORDER BY Category, rnk;""",
    },
    {
        "id": "rfm_sql",
        "title": "10. Customer RFM Metrics & Quintile Scores (CTE + NTILE)",
        "category": "Customers",
        "sql": """WITH cust_rfm AS (
    SELECT
        Customer_ID,
        DATE_DIFF('day', MAX(Order_Date), (SELECT MAX(Order_Date) FROM retail_transactions)) AS recency_days,
        COUNT(DISTINCT Order_ID) AS frequency,
        ROUND(SUM(Sales), 2) AS monetary
    FROM retail_transactions
    GROUP BY Customer_ID
)
SELECT
    Customer_ID,
    recency_days,
    frequency,
    monetary,
    NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
    NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
    NTILE(5) OVER (ORDER BY monetary ASC) AS m_score
FROM cust_rfm
ORDER BY monetary DESC
LIMIT 50;""",
    },
    {
        "id": "pareto_customers",
        "title": "11. Customer Revenue Contribution & Cumulative Share",
        "category": "Customers",
        "sql": """WITH cust AS (
    SELECT Customer_ID, SUM(Sales) AS revenue
    FROM retail_transactions
    GROUP BY Customer_ID
),
ranked AS (
    SELECT
        Customer_ID,
        ROUND(revenue, 2) AS revenue,
        ROUND(SUM(revenue) OVER (ORDER BY revenue DESC)
            / SUM(revenue) OVER () * 100, 2) AS cumulative_rev_pct
    FROM cust
)
SELECT * FROM ranked
ORDER BY revenue DESC
LIMIT 50;""",
    },
    {
        "id": "cohort_first_purchase",
        "title": "12. Quarterly Customer Acquisition Cohorts",
        "category": "Customers",
        "sql": """WITH first_orders AS (
    SELECT
        Customer_ID,
        DATE_TRUNC('quarter', MIN(Order_Date)) AS cohort_quarter
    FROM retail_transactions
    GROUP BY Customer_ID
)
SELECT
    STRFTIME(cohort_quarter, '%Y-Q') || QUARTER(cohort_quarter) AS cohort,
    COUNT(*) AS new_customers
FROM first_orders
GROUP BY cohort_quarter
ORDER BY cohort_quarter;""",
    },
    {
        "id": "market_basket_self_join",
        "title": "13. Sub-Category Co-Occurrence Pairs (Self-Join)",
        "category": "Products",
        "sql": """WITH order_subs AS (
    SELECT DISTINCT Order_ID, Sub_Category
    FROM retail_transactions
)
SELECT
    a.Sub_Category AS item_a,
    b.Sub_Category AS item_b,
    COUNT(*) AS co_occurrences
FROM order_subs a
JOIN order_subs b
    ON a.Order_ID = b.Order_ID
   AND a.Sub_Category < b.Sub_Category
GROUP BY 1, 2
HAVING COUNT(*) >= 10
ORDER BY co_occurrences DESC
LIMIT 20;""",
    },
    {
        "id": "ship_mode_performance",
        "title": "14. Shipping Mode Order Volume & Margin",
        "category": "Operations",
        "sql": """SELECT
    Ship_Mode,
    COUNT(DISTINCT Order_ID) AS orders,
    ROUND(SUM(Sales), 2) AS revenue,
    ROUND(SUM(Profit), 2) AS profit,
    ROUND(SUM(Profit) / NULLIF(SUM(Sales), 0) * 100, 2) AS weighted_margin_pct
FROM retail_transactions
GROUP BY Ship_Mode
ORDER BY orders DESC;""",
    },
    {
        "id": "quarterly_seasonality",
        "title": "15. Calendar Quarter Seasonality Across Years",
        "category": "Seasonality",
        "sql": """SELECT
    QUARTER(Order_Date) AS quarter_num,
    COUNT(DISTINCT Order_ID) AS orders,
    ROUND(SUM(Sales), 2) AS total_revenue,
    ROUND(SUM(Profit), 2) AS total_profit,
    ROUND(AVG(Sales), 2) AS avg_line_sales
FROM retail_transactions
GROUP BY 1
ORDER BY 1;""",
    },
    {
        "id": "high_revenue_low_margin",
        "title": "16. High-Revenue, Negative-Profit Products",
        "category": "Profitability",
        "sql": """SELECT
    Product_Name,
    Category,
    ROUND(SUM(Sales), 2) AS revenue,
    ROUND(SUM(Profit), 2) AS profit,
    ROUND(AVG(Discount) * 100, 1) AS avg_discount_pct
FROM retail_transactions
GROUP BY Product_Name, Category
HAVING SUM(Sales) > 1000 AND SUM(Profit) < 0
ORDER BY profit ASC
LIMIT 20;""",
    },
    {
        "id": "segment_contribution",
        "title": "17. Customer Segment Revenue Share (% of Total)",
        "category": "Customers",
        "sql": """SELECT
    Segment,
    COUNT(DISTINCT Customer_ID) AS unique_customers,
    ROUND(SUM(Sales), 2) AS revenue,
    ROUND(SUM(Sales) / SUM(SUM(Sales)) OVER () * 100, 2) AS revenue_share_pct,
    ROUND(SUM(Profit) / NULLIF(SUM(Sales), 0) * 100, 2) AS weighted_margin_pct
FROM retail_transactions
GROUP BY Segment
ORDER BY revenue DESC;""",
    },
    {
        "id": "day_of_week_orders",
        "title": "18. Day-of-Week Order & Revenue Pattern",
        "category": "Operations",
        "sql": """SELECT
    DAYNAME(Order_Date) AS day_of_week,
    DAYOFWEEK(Order_Date) AS dow_num,
    COUNT(DISTINCT Order_ID) AS orders,
    ROUND(SUM(Sales), 2) AS revenue
FROM retail_transactions
GROUP BY 1, 2
ORDER BY dow_num;""",
    },
    {
        "id": "repeat_vs_single_customers",
        "title": "19. Repeat vs One-Time Buyer Breakdown",
        "category": "Customers",
        "sql": """WITH cust_orders AS (
    SELECT
        Customer_ID,
        COUNT(DISTINCT Order_ID) AS order_count,
        SUM(Sales) AS total_spend
    FROM retail_transactions
    GROUP BY Customer_ID
)
SELECT
    CASE WHEN order_count > 1 THEN 'Repeat Buyer' ELSE 'One-Time Buyer' END AS buyer_type,
    COUNT(*) AS customers,
    ROUND(SUM(total_spend), 2) AS revenue,
    ROUND(AVG(total_spend), 2) AS avg_ltv
FROM cust_orders
GROUP BY 1;""",
    },
    {
        "id": "top_loss_orders",
        "title": "20. Top 20 Worst Loss-Making Orders",
        "category": "Profitability",
        "sql": """SELECT
    Order_ID,
    STRFTIME(MIN(Order_Date), '%Y-%m-%d') AS order_date,
    MAX(Region) AS region,
    MAX(Category) AS primary_category,
    ROUND(SUM(Sales), 2) AS order_sales,
    ROUND(MAX(Discount) * 100, 1) AS max_discount_pct,
    ROUND(SUM(Profit), 2) AS order_profit
FROM retail_transactions
GROUP BY Order_ID
HAVING SUM(Profit) < 0
ORDER BY order_profit ASC
LIMIT 20;""",
    },
]


def validate_readonly_sql(query: str) -> str:
    """Validate that a SQL query is a single, read-only SELECT or CTE statement."""
    cleaned = query.strip()
    if not cleaned:
        raise ValueError("SQL query cannot be empty.")

    # Strip trailing semicolon only; reject multiple statements
    no_trailing = cleaned.rstrip(";").strip()
    if ";" in no_trailing:
        raise ValueError("Multiple SQL statements are not permitted in the workspace.")

    # Strip SQL comments before keyword inspection
    no_comments = re.sub(r"--.*?$|/\*.*?\*/", " ", no_trailing, flags=re.MULTILINE | re.DOTALL).strip()
    upper_start = no_comments.lstrip().upper()
    if not (upper_start.startswith("SELECT") or upper_start.startswith("WITH")):
        raise ValueError("Only read-only SELECT or WITH (CTE) queries are allowed.")

    match = FORBIDDEN_SQL_PATTERN.search(no_comments)
    if match:
        raise ValueError(f"Forbidden SQL operation detected: '{match.group(1).upper()}'.")

    return no_trailing


def get_schema_preview(df: pd.DataFrame) -> dict[str, Any]:
    """Return table schema and sample rows for DuckDB explorer."""
    columns = [
        {"name": str(col), "dtype": str(dtype), "non_null": int(df[col].notna().sum())}
        for col, dtype in df.dtypes.items()
    ]
    preview_df = df.head(10).copy()
    for col in preview_df.select_dtypes(include=["datetime64[ns]", "datetimetz"]).columns:
        preview_df[col] = preview_df[col].dt.strftime("%Y-%m-%d")
    preview_records = preview_df.where(pd.notna(preview_df), None).to_dict(orient="records")
    return {"table_name": "retail_transactions", "row_count": int(len(df)), "columns": columns, "preview": preview_records}


def execute_readonly_query(df: pd.DataFrame, query: str, limit: int = 500) -> dict[str, Any]:
    """Execute a validated read-only SQL query against the in-memory DuckDB table."""
    safe_sql = validate_readonly_sql(query)
    safe_limit = max(1, min(int(limit), 1000))

    start_time = time.perf_counter()
    con = duckdb.connect(database=":memory:")
    try:
        con.register("retail_transactions", df)
        # Disable external file/network access inside DuckDB session
        con.execute("SET enable_external_access = false;")
        wrapped_sql = f"SELECT * FROM ({safe_sql}) AS _q LIMIT {safe_limit}"
        res_df = con.execute(wrapped_sql).fetchdf()
    finally:
        con.close()

    elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

    for col in res_df.select_dtypes(include=["datetime64[ns]", "datetimetz"]).columns:
        res_df[col] = res_df[col].dt.strftime("%Y-%m-%d")

    records = res_df.where(pd.notna(res_df), None).to_dict(orient="records")
    return {
        "columns": list(res_df.columns),
        "rows": records,
        "row_count": int(len(records)),
        "limit_applied": safe_limit,
        "execution_time_ms": elapsed_ms,
    }
