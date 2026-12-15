"""Consistent metric definition layer for RetailIQ.

Single source of truth for all KPIs, margins, order counts, and period-over-period growth.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class MetricDefinition:
    """Human-readable metric specification for UI tooltips and documentation."""

    key: str
    label: str
    formula: str
    description: str


METRIC_DEFINITIONS: dict[str, MetricDefinition] = {
    "total_revenue": MetricDefinition(
        key="total_revenue",
        label="Total Revenue",
        formula="SUM(Sales)",
        description="Gross sales revenue across all filtered transaction line items.",
    ),
    "total_profit": MetricDefinition(
        key="total_profit",
        label="Total Profit",
        formula="SUM(Profit)",
        description="Net profit across all filtered transaction line items (when Profit column is present).",
    ),
    "weighted_profit_margin": MetricDefinition(
        key="weighted_profit_margin",
        label="Weighted Profit Margin (%)",
        formula="(SUM(Profit) / SUM(Sales)) * 100",
        description="Business-level profit margin weighted by sales revenue. Avoids small-order distortion.",
    ),
    "unweighted_transaction_margin": MetricDefinition(
        key="unweighted_transaction_margin",
        label="Mean Line-Item Margin (%)",
        formula="MEAN(Profit / Sales * 100) where Sales != 0",
        description="Unweighted arithmetic mean of individual line-item margins; useful for distribution analysis, not business margin.",
    ),
    "total_orders": MetricDefinition(
        key="total_orders",
        label="Total Orders",
        formula="COUNT(DISTINCT Order_ID)",
        description="Unique customer orders (distinct from transaction line-item count).",
    ),
    "line_items": MetricDefinition(
        key="line_items",
        label="Transaction Line Items",
        formula="COUNT(*)",
        description="Total number of order line items in the filtered dataset.",
    ),
    "average_order_value": MetricDefinition(
        key="average_order_value",
        label="Average Order Value (AOV)",
        formula="SUM(Sales) / COUNT(DISTINCT Order_ID)",
        description="Average gross revenue generated per unique order.",
    ),
    "unique_customers": MetricDefinition(
        key="unique_customers",
        label="Unique Customers",
        formula="COUNT(DISTINCT Customer_ID)",
        description="Number of distinct customers with at least one transaction in the filtered period.",
    ),
    "units_sold": MetricDefinition(
        key="units_sold",
        label="Units Sold",
        formula="SUM(Quantity)",
        description="Total product units sold across all filtered line items.",
    ),
    "loss_making_rate": MetricDefinition(
        key="loss_making_rate",
        label="Loss-Making Line Rate (%)",
        formula="(COUNT(Profit < 0) / COUNT(*)) * 100",
        description="Percentage of transaction line items generating negative profit.",
    ),
}


def compute_weighted_margin(total_profit: float | None, total_revenue: float) -> float | None:
    """Compute weighted profit margin = (Total Profit / Total Revenue) * 100."""
    if total_profit is None or total_revenue == 0 or np.isnan(total_revenue):
        return None
    return round(float(total_profit / total_revenue * 100.0), 2)


def compute_core_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute all core business KPIs consistently from a filtered DataFrame."""
    if df.empty:
        return {
            "total_revenue": 0.0,
            "total_profit": None,
            "weighted_profit_margin": None,
            "unweighted_transaction_margin": None,
            "total_orders": 0,
            "line_items": 0,
            "average_order_value": 0.0,
            "unique_customers": 0,
            "units_sold": 0,
            "loss_making_lines": 0,
            "loss_making_rate": None,
            "return_lines": 0,
            "avg_discount_pct": None,
        }

    total_revenue = float(df["Sales"].sum())
    line_items = int(len(df))

    if "Order_ID" in df.columns and df["Order_ID"].notna().any():
        total_orders = int(df["Order_ID"].nunique())
    else:
        total_orders = line_items

    aov = round(total_revenue / total_orders, 2) if total_orders > 0 else 0.0

    unique_customers = (
        int(df["Customer_ID"].nunique())
        if "Customer_ID" in df.columns and df["Customer_ID"].notna().any()
        else 0
    )
    units_sold = int(df["Quantity"].sum()) if "Quantity" in df.columns else 0

    has_profit = "Profit" in df.columns and df["Profit"].notna().any()
    if has_profit:
        total_profit = round(float(df["Profit"].sum()), 2)
        weighted_margin = compute_weighted_margin(total_profit, total_revenue)
        valid_sales = df[df["Sales"] > 0]
        if not valid_sales.empty:
            unweighted_margin = round(
                float((valid_sales["Profit"] / valid_sales["Sales"] * 100.0).mean()), 2
            )
        else:
            unweighted_margin = None
        loss_lines = int((df["Profit"] < 0).sum())
        loss_rate = round(loss_lines / line_items * 100.0, 2) if line_items > 0 else 0.0
    else:
        total_profit = None
        weighted_margin = None
        unweighted_margin = None
        loss_lines = 0
        loss_rate = None

    return_lines = int((df["Sales"] < 0).sum()) if "Sales" in df.columns else 0
    avg_discount = (
        round(float(df["Discount"].mean() * 100.0), 2)
        if "Discount" in df.columns and df["Discount"].notna().any()
        else None
    )

    return {
        "total_revenue": round(total_revenue, 2),
        "total_profit": total_profit,
        "weighted_profit_margin": weighted_margin,
        "unweighted_transaction_margin": unweighted_margin,
        "total_orders": total_orders,
        "line_items": line_items,
        "average_order_value": aov,
        "unique_customers": unique_customers,
        "units_sold": units_sold,
        "loss_making_lines": loss_lines,
        "loss_making_rate": loss_rate,
        "return_lines": return_lines,
        "avg_discount_pct": avg_discount,
    }


def compute_period_growth(df: pd.DataFrame) -> dict[str, Any]:
    """Compare the latest complete month against the previous month, handling partial periods safely."""
    if df.empty or "Order_Date" not in df.columns:
        return {"available": False, "reason": "No date data available."}

    work = df.dropna(subset=["Order_Date"]).copy()
    if work.empty:
        return {"available": False, "reason": "All Order_Date values are null."}

    max_date = work["Order_Date"].max()
    min_date = work["Order_Date"].min()
    work["YearMonth"] = work["Order_Date"].dt.to_period("M")

    monthly = (
        work.groupby("YearMonth")
        .agg(
            Revenue=("Sales", "sum"),
            Orders=("Order_ID", "nunique") if "Order_ID" in work.columns else ("Sales", "count"),
            Profit=("Profit", "sum") if "Profit" in work.columns else ("Sales", "count"),
            MaxDay=("Order_Date", "max"),
        )
        .sort_index()
    )

    if len(monthly) < 2:
        return {"available": False, "reason": "At least 2 months of data are required for period comparison."}

    # Check if the latest month is partial (ends before the last day of that calendar month)
    latest_period = monthly.index[-1]
    latest_end_of_month = latest_period.to_timestamp(how="end").normalize()
    latest_is_partial = monthly.iloc[-1]["MaxDay"].normalize() < latest_end_of_month

    if latest_is_partial and len(monthly) >= 3:
        curr_idx = -2
        prev_idx = -3
        note = (
            f"Excluded incomplete current month ({latest_period}) ending {max_date.strftime('%Y-%m-%d')}; "
            f"comparing full month {monthly.index[curr_idx]} vs {monthly.index[prev_idx]}."
        )
    else:
        curr_idx = -1
        prev_idx = -2
        note = (
            f"Comparing {monthly.index[curr_idx]} vs {monthly.index[prev_idx]}."
            + (" (Latest month may be partial due to limited history.)" if latest_is_partial else "")
        )

    curr = monthly.iloc[curr_idx]
    prev = monthly.iloc[prev_idx]

    rev_growth = (
        round(float((curr["Revenue"] - prev["Revenue"]) / prev["Revenue"] * 100.0), 2)
        if prev["Revenue"] != 0
        else None
    )
    ord_growth = (
        round(float((curr["Orders"] - prev["Orders"]) / prev["Orders"] * 100.0), 2)
        if prev["Orders"] != 0
        else None
    )

    has_profit = "Profit" in work.columns and work["Profit"].notna().any()
    prof_growth = None
    if has_profit and prev["Profit"] != 0:
        prof_growth = round(float((curr["Profit"] - prev["Profit"]) / abs(prev["Profit"]) * 100.0), 2)

    return {
        "available": True,
        "current_period": str(monthly.index[curr_idx]),
        "previous_period": str(monthly.index[prev_idx]),
        "latest_period_partial": bool(latest_is_partial),
        "revenue_growth_pct": rev_growth,
        "order_growth_pct": ord_growth,
        "profit_growth_pct": prof_growth,
        "date_range": f"{min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')}",
        "note": note,
    }
