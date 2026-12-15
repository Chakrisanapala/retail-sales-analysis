"""Product Intelligence & Market-Basket Analysis."""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from typing import Any

import pandas as pd

from backend.app.core.metrics import compute_weighted_margin


def compute_product_intelligence(df: pd.DataFrame) -> dict[str, Any]:
    """Compute product rankings, loss-makers, matrix, discount distribution, and market-basket rules."""
    if df.empty:
        return {"available": False, "reason": "No records in current filter."}

    prod_col = "Product_Name" if "Product_Name" in df.columns else "Sub_Category"
    if prod_col not in df.columns:
        return {"available": False, "reason": "Product_Name or Sub_Category column required."}

    has_profit = "Profit" in df.columns and df["Profit"].notna().any()
    has_discount = "Discount" in df.columns and df["Discount"].notna().any()

    agg_spec: dict[str, Any] = {
        "revenue": ("Sales", "sum"),
        "orders": ("Order_ID", "nunique") if "Order_ID" in df.columns else ("Sales", "count"),
        "units": ("Quantity", "sum") if "Quantity" in df.columns else ("Sales", "count"),
        "return_lines": ("Sales", lambda s: int((s < 0).sum())),
    }
    if has_profit:
        agg_spec["profit"] = ("Profit", "sum")
    if has_discount:
        agg_spec["avg_discount"] = ("Discount", "mean")
    if "Category" in df.columns:
        agg_spec["category"] = ("Category", "first")
    if "Sub_Category" in df.columns:
        agg_spec["sub_category"] = ("Sub_Category", "first")

    prod_df = df.groupby(prod_col, as_index=False).agg(**agg_spec)
    total_rev = float(prod_df["revenue"].sum()) or 1.0

    def _to_row(r: pd.Series) -> dict[str, Any]:
        rev = round(float(r["revenue"]), 2)
        prof = round(float(r["profit"]), 2) if has_profit else None
        return {
            "product": str(r[prod_col]),
            "category": str(r["category"]) if "category" in r else "N/A",
            "sub_category": str(r["sub_category"]) if "sub_category" in r else "N/A",
            "revenue": rev,
            "revenue_share_pct": round(rev / total_rev * 100.0, 2),
            "profit": prof,
            "weighted_margin_pct": compute_weighted_margin(prof, rev),
            "orders": int(r["orders"]),
            "units": int(r["units"]),
            "avg_discount_pct": round(float(r["avg_discount"]) * 100.0, 1) if has_discount else None,
            "return_lines": int(r["return_lines"]),
        }

    top_by_revenue = [_to_row(r) for _, r in prod_df.sort_values("revenue", ascending=False).head(15).iterrows()]
    top_by_profit = (
        [_to_row(r) for _, r in prod_df.sort_values("profit", ascending=False).head(15).iterrows()]
        if has_profit
        else []
    )
    loss_makers = (
        [
            _to_row(r)
            for _, r in prod_df[prod_df["profit"] < 0].sort_values("profit", ascending=True).head(15).iterrows()
        ]
        if has_profit
        else []
    )

    # Product matrix (top 60 products by revenue)
    matrix = [_to_row(r) for _, r in prod_df.sort_values("revenue", ascending=False).head(60).iterrows()]

    # Top 10 concentration
    top_10_rev_share = round(
        float(prod_df.sort_values("revenue", ascending=False).head(10)["revenue"].sum() / total_rev * 100.0), 2
    )

    # Discount distribution
    discount_dist: list[dict[str, Any]] = []
    if has_discount:
        bins = [-0.001, 0.001, 0.10, 0.20, 0.30, 0.50, 1.0]
        labels = ["0%", "1-10%", "11-20%", "21-30%", "31-50%", ">50%"]
        b = pd.cut(df["Discount"], bins=bins, labels=labels)
        cnts = b.value_counts().reindex(labels, fill_value=0)
        discount_dist = [{"band": str(k), "line_items": int(v)} for k, v in cnts.items()]

    # Market-basket analysis at Sub_Category level per Order_ID
    basket_rules: list[dict[str, Any]] = []
    basket_col = "Sub_Category" if "Sub_Category" in df.columns else prod_col
    if "Order_ID" in df.columns and df["Order_ID"].nunique() >= 20:
        baskets = df.groupby("Order_ID")[basket_col].apply(lambda s: sorted(set(s.dropna().astype(str))))
        multi_baskets = baskets[baskets.apply(len) >= 2]
        n_orders = len(baskets)
        if n_orders > 0 and not multi_baskets.empty:
            item_counts: Counter[str] = Counter()
            pair_counts: Counter[tuple[str, str]] = Counter()
            for items in baskets:
                for it in items:
                    item_counts[it] += 1
                if len(items) >= 2:
                    for a, b_item in combinations(items, 2):
                        pair_counts[(a, b_item)] += 1

            for (a, b_item), co_cnt in pair_counts.most_common(30):
                if co_cnt < 5:
                    continue
                supp_ab = co_cnt / n_orders
                supp_a = item_counts[a] / n_orders
                supp_b = item_counts[b_item] / n_orders
                conf_a_to_b = co_cnt / item_counts[a]
                lift = conf_a_to_b / supp_b if supp_b > 0 else 0.0
                basket_rules.append(
                    {
                        "antecedent": a,
                        "consequent": b_item,
                        "co_occurrences": int(co_cnt),
                        "support_pct": round(supp_ab * 100.0, 2),
                        "confidence_pct": round(conf_a_to_b * 100.0, 2),
                        "lift": round(lift, 2),
                    }
                )
            basket_rules.sort(key=lambda x: x["lift"], reverse=True)
            basket_rules = basket_rules[:12]

    return {
        "available": True,
        "summary": {
            "unique_products": int(len(prod_df)),
            "top_10_revenue_share_pct": top_10_rev_share,
            "loss_making_product_count": int((prod_df["profit"] < 0).sum()) if has_profit else 0,
            "return_lines": int((df["Sales"] < 0).sum()),
        },
        "top_by_revenue": top_by_revenue,
        "top_by_profit": top_by_profit,
        "loss_makers": loss_makers,
        "matrix": matrix,
        "discount_distribution": discount_dist,
        "market_basket_rules": basket_rules,
    }
