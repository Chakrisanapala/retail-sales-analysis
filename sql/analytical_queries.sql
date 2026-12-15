-- RetailIQ Analytical SQL Library (DuckDB Dialect)
-- Table: retail_transactions

-- 1. Executive KPI Summary
SELECT
    COUNT(DISTINCT Order_ID) AS unique_orders,
    COUNT(*) AS line_items,
    ROUND(SUM(Sales), 2) AS total_revenue,
    ROUND(SUM(Profit), 2) AS total_profit,
    ROUND(SUM(Profit) / NULLIF(SUM(Sales), 0) * 100, 2) AS weighted_margin_pct
FROM retail_transactions;

-- 2. Discount Band Margin Leakage
SELECT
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
    ROUND(SUM(Profit) / NULLIF(SUM(Sales), 0) * 100, 2) AS weighted_margin_pct
FROM retail_transactions
GROUP BY 1
ORDER BY weighted_margin_pct DESC;

-- 3. Year-over-Year Revenue Growth (LAG)
WITH yearly AS (
    SELECT YEAR(Order_Date) AS sales_year, ROUND(SUM(Sales), 2) AS revenue
    FROM retail_transactions
    GROUP BY 1
)
SELECT
    sales_year,
    revenue,
    ROUND((revenue - LAG(revenue) OVER (ORDER BY sales_year))
        / NULLIF(LAG(revenue) OVER (ORDER BY sales_year), 0) * 100, 2) AS yoy_growth_pct
FROM yearly
ORDER BY sales_year;
