"""Executive Overview & Sales Intelligence analytics."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from backend.app.core.metrics import (
    METRIC_DEFINITIONS,
    compute_core_kpis,
    compute_period_growth,
    compute_weighted_margin,
)


def compute_executive_overview(df: pd.DataFrame) -> dict[str, Any]:
    """Compute Executive Dashboard KPIs, trends, category/region breakdown, alerts, and insights."""
    kpis = compute_core_kpis(df)
    growth = compute_period_growth(df)
    has_profit = "Profit" in df.columns and df["Profit"].notna().any()

    if df.empty:
        return {
            "kpis": kpis,
            "growth": growth,
            "metric_definitions": {k: vars(v) for k, v in METRIC_DEFINITIONS.items()},
            "monthly_trend": [],
            "category_performance": [],
            "regional_performance": [],
            "top_products": [],
            "loss_making_products": [],
            "alerts": [],
            "insights": ["No records match the current filter selection."],
        }

    # Monthly trend
    monthly = (
        df.assign(Period=df["Order_Date"].dt.to_period("M").astype(str))
        .groupby("Period", as_index=False)
        .agg(
            revenue=("Sales", "sum"),
            profit=("Profit", "sum") if has_profit else ("Sales", "count"),
            orders=("Order_ID", "nunique") if "Order_ID" in df.columns else ("Sales", "count"),
        )
        .sort_values("Period")
    )
    if not has_profit:
        monthly["profit"] = None
    monthly_trend = [
        {
            "period": row["Period"],
            "revenue": round(float(row["revenue"]), 2),
            "profit": round(float(row["profit"]), 2) if row["profit"] is not None else None,
            "orders": int(row["orders"]),
        }
        for _, row in monthly.iterrows()
    ]

    # Category performance
    cat_perf: list[dict[str, Any]] = []
    if "Category" in df.columns:
        cat_grp = df.groupby("Category", as_index=False).agg(
            revenue=("Sales", "sum"),
            profit=("Profit", "sum") if has_profit else ("Sales", "count"),
            orders=("Order_ID", "nunique") if "Order_ID" in df.columns else ("Sales", "count"),
            line_items=("Sales", "count"),
        )
        total_rev = kpis["total_revenue"] or 1.0
        for _, row in cat_grp.sort_values("revenue", ascending=False).iterrows():
            prof = round(float(row["profit"]), 2) if has_profit else None
            rev = round(float(row["revenue"]), 2)
            cat_perf.append(
                {
                    "category": str(row["Category"]),
                    "revenue": rev,
                    "revenue_share_pct": round(rev / total_rev * 100.0, 2),
                    "profit": prof,
                    "weighted_margin_pct": compute_weighted_margin(prof, rev),
                    "orders": int(row["orders"]),
                    "line_items": int(row["line_items"]),
                }
            )

    # Regional performance
    reg_perf: list[dict[str, Any]] = []
    if "Region" in df.columns:
        reg_grp = df.groupby("Region", as_index=False).agg(
            revenue=("Sales", "sum"),
            profit=("Profit", "sum") if has_profit else ("Sales", "count"),
            orders=("Order_ID", "nunique") if "Order_ID" in df.columns else ("Sales", "count"),
        )
        for _, row in reg_grp.sort_values("revenue", ascending=False).iterrows():
            prof = round(float(row["profit"]), 2) if has_profit else None
            rev = round(float(row["revenue"]), 2)
            reg_perf.append(
                {
                    "region": str(row["Region"]),
                    "revenue": rev,
                    "profit": prof,
                    "weighted_margin_pct": compute_weighted_margin(prof, rev),
                    "orders": int(row["orders"]),
                }
            )

    # Top & loss-making products
    prod_col = "Product_Name" if "Product_Name" in df.columns else "Sub_Category"
    top_products: list[dict[str, Any]] = []
    loss_products: list[dict[str, Any]] = []
    if prod_col in df.columns:
        p_grp = df.groupby(prod_col, as_index=False).agg(
            revenue=("Sales", "sum"),
            profit=("Profit", "sum") if has_profit else ("Sales", "count"),
            units=("Quantity", "sum") if "Quantity" in df.columns else ("Sales", "count"),
        )
        for _, row in p_grp.sort_values("revenue", ascending=False).head(8).iterrows():
            rev = round(float(row["revenue"]), 2)
            prof = round(float(row["profit"]), 2) if has_profit else None
            top_products.append(
                {
                    "product": str(row[prod_col]),
                    "revenue": rev,
                    "profit": prof,
                    "weighted_margin_pct": compute_weighted_margin(prof, rev),
                    "units": int(row["units"]),
                }
            )
        if has_profit:
            neg = p_grp[p_grp["profit"] < 0].sort_values("profit", ascending=True).head(8)
            for _, row in neg.iterrows():
                rev = round(float(row["revenue"]), 2)
                prof = round(float(row["profit"]), 2)
                loss_products.append(
                    {
                        "product": str(row[prod_col]),
                        "revenue": rev,
                        "profit": prof,
                        "weighted_margin_pct": compute_weighted_margin(prof, rev),
                        "units": int(row["units"]),
                    }
                )

    # Evidence-based alerts & insights
    alerts: list[dict[str, str]] = []
    insights: list[str] = []

    if cat_perf:
        top_cat = cat_perf[0]
        insights.append(
            f"{top_cat['category']} is the largest revenue driver (${top_cat['revenue']:,.0f}, "
            f"{top_cat['revenue_share_pct']}% of filtered revenue)"
            + (
                f" with a {top_cat['weighted_margin_pct']}% weighted profit margin."
                if top_cat["weighted_margin_pct"] is not None
                else "."
            )
        )
        if has_profit:
            best_margin_cat = max(
                (c for c in cat_perf if c["weighted_margin_pct"] is not None),
                key=lambda x: x["weighted_margin_pct"],
                default=None,
            )
            if best_margin_cat and best_margin_cat["category"] != top_cat["category"]:
                insights.append(
                    f"{best_margin_cat['category']} achieves the highest weighted margin at "
                    f"{best_margin_cat['weighted_margin_pct']}%."
                )

    if reg_perf and has_profit:
        valid_regs = [r for r in reg_perf if r["weighted_margin_pct"] is not None]
        if valid_regs:
            best_reg = max(valid_regs, key=lambda x: x["weighted_margin_pct"])
            worst_reg = min(valid_regs, key=lambda x: x["weighted_margin_pct"])
            insights.append(
                f"Regional margin spread: {best_reg['region']} leads at {best_reg['weighted_margin_pct']}%, "
                f"while {worst_reg['region']} trails at {worst_reg['weighted_margin_pct']}%."
            )
            if worst_reg["weighted_margin_pct"] < 5.0:
                alerts.append(
                    {
                        "severity": "warning",
                        "title": f"Low Regional Margin: {worst_reg['region']}",
                        "detail": f"Weighted margin in {worst_reg['region']} is {worst_reg['weighted_margin_pct']}%.",
                    }
                )

    if has_profit and "Discount" in df.columns:
        high_disc = df[df["Discount"] >= 0.30]
        if not high_disc.empty:
            loss_pct = round(float((high_disc["Profit"] < 0).mean() * 100.0), 1)
            avg_prof_hd = round(float(high_disc["Profit"].mean()), 2)
            insights.append(
                f"High-discount orders (>=30% discount, n={len(high_disc):,}) are unprofitable in "
                f"{loss_pct}% of line items (mean profit ${avg_prof_hd:,.2f})."
            )
            if loss_pct >= 50.0:
                alerts.append(
                    {
                        "severity": "critical",
                        "title": "High-Discount Margin Leakage",
                        "detail": f"{loss_pct}% of line items with >=30% discount generate negative profit.",
                    }
                )

    if loss_products:
        worst_p = loss_products[0]
        alerts.append(
            {
                "severity": "warning",
                "title": "Top Loss-Making Product",
                "detail": f"{worst_p['product']} generated ${worst_p['profit']:,.2f} profit on ${worst_p['revenue']:,.2f} sales.",
            }
        )

    return {
        "kpis": kpis,
        "growth": growth,
        "metric_definitions": {k: vars(v) for k, v in METRIC_DEFINITIONS.items()},
        "monthly_trend": monthly_trend,
        "category_performance": cat_perf,
        "regional_performance": reg_perf,
        "top_products": top_products,
        "loss_making_products": loss_products,
        "alerts": alerts,
        "insights": insights,
    }


def compute_sales_intelligence(df: pd.DataFrame, granularity: str = "M") -> dict[str, Any]:
    """Compute multi-granularity sales trends, YoY/MoM growth, seasonality, and distribution."""
    if df.empty:
        return {"trend": [], "subcategories": [], "segments": [], "seasonality": [], "order_distribution": []}

    has_profit = "Profit" in df.columns and df["Profit"].notna().any()
    freq_map = {"D": "D", "W": "W", "M": "M", "Q": "Q"}
    freq = freq_map.get(granularity.upper(), "M")

    trend_df = (
        df.assign(Period=df["Order_Date"].dt.to_period(freq).astype(str))
        .groupby("Period", as_index=False)
        .agg(
            revenue=("Sales", "sum"),
            profit=("Profit", "sum") if has_profit else ("Sales", "count"),
            orders=("Order_ID", "nunique") if "Order_ID" in df.columns else ("Sales", "count"),
        )
        .sort_values("Period")
    )
    trend_df["mom_pct"] = (trend_df["revenue"].pct_change() * 100.0).round(2)

    trend = [
        {
            "period": row["Period"],
            "revenue": round(float(row["revenue"]), 2),
            "profit": round(float(row["profit"]), 2) if has_profit else None,
            "orders": int(row["orders"]),
            "growth_pct": float(row["mom_pct"]) if pd.notna(row["mom_pct"]) else None,
        }
        for _, row in trend_df.iterrows()
    ]

    # Sub-categories
    subcategories: list[dict[str, Any]] = []
    if "Sub_Category" in df.columns:
        sub_grp = df.groupby(["Category", "Sub_Category"] if "Category" in df.columns else ["Sub_Category"], as_index=False).agg(
            revenue=("Sales", "sum"),
            profit=("Profit", "sum") if has_profit else ("Sales", "count"),
            units=("Quantity", "sum") if "Quantity" in df.columns else ("Sales", "count"),
        )
        for _, row in sub_grp.sort_values("revenue", ascending=False).iterrows():
            rev = round(float(row["revenue"]), 2)
            prof = round(float(row["profit"]), 2) if has_profit else None
            subcategories.append(
                {
                    "category": str(row["Category"]) if "Category" in row else "All",
                    "sub_category": str(row["Sub_Category"]),
                    "revenue": rev,
                    "profit": prof,
                    "weighted_margin_pct": compute_weighted_margin(prof, rev),
                    "units": int(row["units"]),
                }
            )

    # Segments
    segments: list[dict[str, Any]] = []
    if "Segment" in df.columns:
        seg_grp = df.groupby("Segment", as_index=False).agg(
            revenue=("Sales", "sum"),
            profit=("Profit", "sum") if has_profit else ("Sales", "count"),
            orders=("Order_ID", "nunique") if "Order_ID" in df.columns else ("Sales", "count"),
        )
        tot = float(df["Sales"].sum()) or 1.0
        for _, row in seg_grp.sort_values("revenue", ascending=False).iterrows():
            rev = round(float(row["revenue"]), 2)
            prof = round(float(row["profit"]), 2) if has_profit else None
            segments.append(
                {
                    "segment": str(row["Segment"]),
                    "revenue": rev,
                    "share_pct": round(rev / tot * 100.0, 2),
                    "profit": prof,
                    "weighted_margin_pct": compute_weighted_margin(prof, rev),
                    "orders": int(row["orders"]),
                }
            )

    # Seasonality by calendar month (across all years)
    season_df = (
        df.assign(MonthNum=df["Order_Date"].dt.month, MonthName=df["Order_Date"].dt.strftime("%b"))
        .groupby(["MonthNum", "MonthName"], as_index=False)
        .agg(revenue=("Sales", "sum"), orders=("Order_ID", "nunique") if "Order_ID" in df.columns else ("Sales", "count"))
        .sort_values("MonthNum")
    )
    seasonality = [
        {"month": row["MonthName"], "revenue": round(float(row["revenue"]), 2), "orders": int(row["orders"])}
        for _, row in season_df.iterrows()
    ]

    # Order value histogram bins
    order_vals = (
        df.groupby("Order_ID")["Sales"].sum() if "Order_ID" in df.columns else df["Sales"]
    )
    bins = [0, 50, 150, 300, 600, 1200, 2500, float("inf")]
    labels = ["$0-50", "$50-150", "$150-300", "$300-600", "$600-1.2K", "$1.2K-2.5K", "$2.5K+"]
    binned = pd.cut(order_vals.clip(lower=0), bins=bins, labels=labels, include_lowest=True)
    dist_counts = binned.value_counts().reindex(labels, fill_value=0)
    order_distribution = [{"bucket": str(k), "orders": int(v)} for k, v in dist_counts.items()]

    return {
        "trend": trend,
        "subcategories": subcategories,
        "segments": segments,
        "seasonality": seasonality,
        "order_distribution": order_distribution,
    }
