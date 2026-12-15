"""Pricing & Profitability Intelligence + What-If Simulator."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from backend.app.core.metrics import compute_weighted_margin


def compute_pricing_intelligence(df: pd.DataFrame) -> dict[str, Any]:
    """Analyze discount bands, margin leakage, and category/region profitability."""
    if df.empty or "Profit" not in df.columns or "Discount" not in df.columns:
        return {
            "available": False,
            "reason": "Both Profit and Discount columns are required for Pricing & Profitability analysis.",
        }

    work = df.dropna(subset=["Profit", "Discount", "Sales"]).copy()
    if work.empty:
        return {"available": False, "reason": "No valid Profit/Discount rows."}

    bins = [-0.001, 0.001, 0.10, 0.20, 0.30, 0.50, 1.0]
    labels = ["0% (No Discount)", "1-10%", "11-20%", "21-30%", "31-50%", ">50%"]
    work["Discount_Band"] = pd.cut(work["Discount"], bins=bins, labels=labels)

    band_grp = work.groupby("Discount_Band", observed=False, as_index=False).agg(
        line_items=("Sales", "count"),
        revenue=("Sales", "sum"),
        profit=("Profit", "sum"),
        loss_lines=("Profit", lambda s: int((s < 0).sum())),
        avg_profit=("Profit", "mean"),
    )
    discount_bands = []
    for _, r in band_grp.iterrows():
        cnt = int(r["line_items"])
        rev = round(float(r["revenue"]), 2)
        prof = round(float(r["profit"]), 2)
        discount_bands.append(
            {
                "band": str(r["Discount_Band"]),
                "line_items": cnt,
                "revenue": rev,
                "profit": prof,
                "weighted_margin_pct": compute_weighted_margin(prof, rev),
                "loss_rate_pct": round(int(r["loss_lines"]) / cnt * 100.0, 2) if cnt > 0 else 0.0,
                "avg_profit": round(float(r["avg_profit"]), 2) if cnt > 0 else 0.0,
            }
        )

    # Margin leakage summary
    loss_df = work[work["Profit"] < 0]
    discounted_loss_df = work[(work["Profit"] < 0) & (work["Discount"] > 0)]
    total_loss_amount = round(float(loss_df["Profit"].sum()), 2)
    discounted_loss_amount = round(float(discounted_loss_df["Profit"].sum()), 2)

    # Category x Discount Band summary
    cat_profitability: list[dict[str, Any]] = []
    if "Category" in work.columns:
        for cat, grp in work.groupby("Category"):
            no_disc = grp[grp["Discount"] == 0]
            hi_disc = grp[grp["Discount"] >= 0.20]
            cat_profitability.append(
                {
                    "category": str(cat),
                    "total_revenue": round(float(grp["Sales"].sum()), 2),
                    "total_profit": round(float(grp["Profit"].sum()), 2),
                    "weighted_margin_pct": compute_weighted_margin(
                        float(grp["Profit"].sum()), float(grp["Sales"].sum())
                    ),
                    "zero_disc_margin_pct": compute_weighted_margin(
                        float(no_disc["Profit"].sum()), float(no_disc["Sales"].sum())
                    )
                    if not no_disc.empty
                    else None,
                    "high_disc_margin_pct": compute_weighted_margin(
                        float(hi_disc["Profit"].sum()), float(hi_disc["Sales"].sum())
                    )
                    if not hi_disc.empty
                    else None,
                    "avg_discount_pct": round(float(grp["Discount"].mean() * 100.0), 2),
                }
            )

    # Sample scatter points (capped at 600 for smooth frontend rendering)
    sample = work.sample(min(600, len(work)), random_state=42)
    scatter_points = [
        {
            "discount_pct": round(float(r["Discount"] * 100.0), 1),
            "sales": round(float(r["Sales"]), 2),
            "profit": round(float(r["Profit"]), 2),
            "category": str(r["Category"]) if "Category" in r else "All",
        }
        for _, r in sample.iterrows()
    ]

    return {
        "available": True,
        "summary": {
            "total_loss_lines": int(len(loss_df)),
            "total_loss_amount": total_loss_amount,
            "discounted_loss_lines": int(len(discounted_loss_df)),
            "discounted_loss_amount": discounted_loss_amount,
            "avg_discount_pct": round(float(work["Discount"].mean() * 100.0), 2),
        },
        "discount_bands": discount_bands,
        "category_profitability": cat_profitability,
        "scatter_points": scatter_points,
        "methodology_note": (
            "Associations between discount bands and profit are descriptive. Without product unit-cost "
            "and price-elasticity experiments, causal revenue lift from discounting cannot be assumed."
        ),
    }


def simulate_pricing_scenario(
    df: pd.DataFrame,
    target_discount_pct: float,
    assumed_volume_change_pct: float = 0.0,
    category: str | None = None,
    region: str | None = None,
) -> dict[str, Any]:
    """Transparent what-if discount simulation using implied baseline (0%-discount) cost structure."""
    if df.empty or "Profit" not in df.columns or "Discount" not in df.columns:
        return {"available": False, "reason": "Profit and Discount columns are required."}

    work = df.copy()
    if category and "Category" in work.columns:
        work = work[work["Category"] == category]
    if region and "Region" in work.columns:
        work = work[work["Region"] == region]

    if work.empty:
        return {"available": False, "reason": "No records match the selected simulator scope."}

    # Current baseline
    curr_sales = float(work["Sales"].sum())
    curr_profit = float(work["Profit"].sum())
    curr_margin = compute_weighted_margin(curr_profit, curr_sales) or 0.0

    # Implied list price = Sales / (1 - Discount) for Discount < 1
    valid = work[work["Discount"] < 0.99].copy()
    implied_list_revenue = float((valid["Sales"] / (1.0 - valid["Discount"])).sum())
    # Implied cost = Sales - Profit (accounting identity)
    implied_cost = float((valid["Sales"] - valid["Profit"]).sum())

    # Break-even discount = 1 - (implied_cost / implied_list_revenue)
    break_even_discount_pct = (
        round((1.0 - implied_cost / implied_list_revenue) * 100.0, 2)
        if implied_list_revenue > 0
        else None
    )

    vol_factor = 1.0 + (assumed_volume_change_pct / 100.0)
    new_disc = target_discount_pct / 100.0
    sim_sales = implied_list_revenue * (1.0 - new_disc) * vol_factor
    sim_cost = implied_cost * vol_factor
    sim_profit = sim_sales - sim_cost
    sim_margin = compute_weighted_margin(sim_profit, sim_sales) or 0.0

    return {
        "available": True,
        "scope": {"category": category or "All", "region": region or "All", "records": int(len(work))},
        "current": {
            "revenue": round(curr_sales, 2),
            "profit": round(curr_profit, 2),
            "weighted_margin_pct": curr_margin,
            "avg_discount_pct": round(float(work["Discount"].mean() * 100.0), 2),
        },
        "simulated": {
            "target_discount_pct": round(target_discount_pct, 2),
            "assumed_volume_change_pct": round(assumed_volume_change_pct, 2),
            "revenue": round(sim_sales, 2),
            "profit": round(sim_profit, 2),
            "weighted_margin_pct": sim_margin,
            "profit_delta": round(sim_profit - curr_profit, 2),
        },
        "break_even_discount_pct": break_even_discount_pct,
        "assumptions": [
            "Implied list revenue is reconstructed as Sales / (1 - Discount).",
            "Implied direct cost is derived as Sales - Profit and scaled linearly with assumed volume change.",
            "Volume change is a user-supplied scenario parameter, not a causal demand elasticity estimate.",
        ],
    }
