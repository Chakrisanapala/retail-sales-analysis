"""Customer Intelligence: RFM segmentation, Pareto concentration, and cohort retention."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _safe_qcut_score(series: pd.Series, q: int = 5, reverse: bool = False) -> pd.Series:
    """Assign 1..q quantile scores safely even when ties collapse bin edges."""
    if series.nunique() <= 1:
        return pd.Series(3, index=series.index, dtype=int)
    ranked = series.rank(method="first")
    bins = pd.qcut(ranked, q=min(q, len(series)), labels=False, duplicates="drop") + 1
    if reverse:
        max_b = int(bins.max())
        bins = (max_b + 1) - bins
    return bins.astype(int)


def _assign_rfm_segment(row: pd.Series) -> str:
    """Transparent, rule-based RFM customer segmentation."""
    r, f, m = int(row["R_Score"]), int(row["F_Score"]), int(row["M_Score"])
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if f >= 4 and r >= 3:
        return "Loyal Customers"
    if r >= 4 and f <= 2:
        return "Recent / New Customers"
    if r >= 3 and m >= 3:
        return "Potential Loyalists"
    if r <= 2 and (f >= 3 or m >= 3):
        return "At-Risk High Value"
    if r <= 2 and f <= 2:
        return "Dormant / Low Activity"
    return "Need Attention"


def compute_customer_intelligence(df: pd.DataFrame) -> dict[str, Any]:
    """Compute RFM segmentation, Pareto 80/20 concentration, repeat rate, and cohort retention."""
    if df.empty or "Customer_ID" not in df.columns:
        return {
            "available": False,
            "reason": "Customer_ID column is required for Customer Intelligence.",
        }

    has_profit = "Profit" in df.columns and df["Profit"].notna().any()
    snapshot_date = df["Order_Date"].max() + pd.Timedelta(days=1)

    agg_spec: dict[str, Any] = {
        "last_order": ("Order_Date", "max"),
        "first_order": ("Order_Date", "min"),
        "frequency": ("Order_ID", "nunique") if "Order_ID" in df.columns else ("Order_Date", "count"),
        "monetary": ("Sales", "sum"),
    }
    if has_profit:
        agg_spec["profit"] = ("Profit", "sum")
    if "Customer_Name" in df.columns:
        agg_spec["customer_name"] = ("Customer_Name", "first")
    if "Segment" in df.columns:
        agg_spec["segment"] = ("Segment", "first")

    rfm = df.groupby("Customer_ID", as_index=False).agg(**agg_spec)
    rfm["recency_days"] = (snapshot_date - rfm["last_order"]).dt.days.astype(int)

    rfm["R_Score"] = _safe_qcut_score(rfm["recency_days"], q=5, reverse=True)
    rfm["F_Score"] = _safe_qcut_score(rfm["frequency"], q=5, reverse=False)
    rfm["M_Score"] = _safe_qcut_score(rfm["monetary"], q=5, reverse=False)
    rfm["RFM_Segment"] = rfm.apply(_assign_rfm_segment, axis=1)

    # Segment summary
    seg_summary = (
        rfm.groupby("RFM_Segment", as_index=False)
        .agg(
            customers=("Customer_ID", "count"),
            total_revenue=("monetary", "sum"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
        )
        .sort_values("total_revenue", ascending=False)
    )
    tot_cust = len(rfm) or 1
    tot_rev = float(rfm["monetary"].sum()) or 1.0
    segment_rows = [
        {
            "segment": str(r["RFM_Segment"]),
            "customers": int(r["customers"]),
            "customer_share_pct": round(int(r["customers"]) / tot_cust * 100.0, 2),
            "total_revenue": round(float(r["total_revenue"]), 2),
            "revenue_share_pct": round(float(r["total_revenue"]) / tot_rev * 100.0, 2),
            "avg_recency_days": round(float(r["avg_recency_days"]), 1),
            "avg_frequency": round(float(r["avg_frequency"]), 2),
            "avg_monetary": round(float(r["avg_monetary"]), 2),
        }
        for _, r in seg_summary.iterrows()
    ]

    # Pareto concentration
    sorted_m = rfm.sort_values("monetary", ascending=False).reset_index(drop=True)
    sorted_m["cum_rev_pct"] = sorted_m["monetary"].cumsum() / tot_rev * 100.0
    top_20_idx = max(1, int(np.ceil(0.20 * len(sorted_m))))
    top_20_rev_share = round(float(sorted_m.iloc[:top_20_idx]["monetary"].sum() / tot_rev * 100.0), 2)

    pareto_points = []
    step = max(1, len(sorted_m) // 25)
    for i in range(step - 1, len(sorted_m), step):
        pareto_points.append(
            {
                "customer_pct": round((i + 1) / len(sorted_m) * 100.0, 1),
                "revenue_pct": round(float(sorted_m.iloc[i]["cum_rev_pct"]), 2),
            }
        )

    repeat_customers = int((rfm["frequency"] > 1).sum())
    repeat_rate = round(repeat_customers / tot_cust * 100.0, 2)
    avg_freq = round(float(rfm["frequency"].mean()), 2)

    # Top customers table
    top_customers = []
    for _, r in sorted_m.head(20).iterrows():
        top_customers.append(
            {
                "customer_id": str(r["Customer_ID"]),
                "customer_name": str(r["customer_name"]) if "customer_name" in r else str(r["Customer_ID"]),
                "business_segment": str(r["segment"]) if "segment" in r else "N/A",
                "rfm_segment": str(r["RFM_Segment"]),
                "recency_days": int(r["recency_days"]),
                "frequency": int(r["frequency"]),
                "monetary": round(float(r["monetary"]), 2),
                "profit": round(float(r["profit"]), 2) if has_profit else None,
            }
        )

    # Quarterly Cohort Retention (first purchase quarter -> active in subsequent quarters)
    work = df[["Customer_ID", "Order_Date"]].copy()
    work["OrderQ"] = work["Order_Date"].dt.to_period("Q")
    first_q = work.groupby("Customer_ID")["OrderQ"].min().rename("CohortQ")
    work = work.join(first_q, on="Customer_ID")
    work["CohortIndex"] = (work["OrderQ"] - work["CohortQ"]).apply(lambda x: x.n)
    cohort_counts = (
        work.groupby(["CohortQ", "CohortIndex"])["Customer_ID"].nunique().unstack(fill_value=0)
    )
    # Limit to latest 8 cohorts and first 8 quarters for clean UI display
    cohort_counts = cohort_counts.tail(8)
    cohort_cols = [c for c in cohort_counts.columns if 0 <= int(c) <= 7]
    cohort_counts = cohort_counts[cohort_cols]
    cohort_sizes = cohort_counts[0] if 0 in cohort_counts.columns else cohort_counts.iloc[:, 0]
    retention = cohort_counts.divide(cohort_sizes, axis=0) * 100.0

    cohort_matrix = [
        {
            "cohort": str(idx),
            "size": int(cohort_sizes.loc[idx]),
            "retention": {f"Q+{int(c)}": round(float(retention.loc[idx, c]), 1) for c in cohort_cols},
        }
        for idx in retention.index
    ]

    return {
        "available": True,
        "summary": {
            "unique_customers": tot_cust,
            "repeat_customers": repeat_customers,
            "repeat_purchase_rate_pct": repeat_rate,
            "avg_purchase_frequency": avg_freq,
            "top_20_pct_revenue_share": top_20_rev_share,
            "snapshot_date": snapshot_date.strftime("%Y-%m-%d"),
        },
        "segmentation_rules": (
            "Customers are scored 1-5 on Recency (lower days = 5), Frequency (higher orders = 5), "
            "and Monetary (higher revenue = 5) via rank-based quintiles. Dormant/At-Risk labels reflect "
            "observed inactivity relative to snapshot date rather than confirmed churn."
        ),
        "segments": segment_rows,
        "pareto_curve": pareto_points,
        "top_customers": top_customers,
        "cohort_retention": cohort_matrix,
    }
