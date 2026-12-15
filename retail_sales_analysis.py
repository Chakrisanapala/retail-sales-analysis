"""RetailIQ Batch CLI Analysis Entrypoint.

Preserves and upgrades the original retail_sales_analysis.py batch workflow:
- Supports real Sample Superstore CSV, custom CSV/Excel via --csv, or synthetic demo mode.
- Uses the unified metric definition layer (weighted profit margin = Total Profit / Total Sales * 100).
- Generates a clean, unclipped 6-panel Matplotlib static dashboard at output/retail_dashboard.png.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import seaborn as sns

from backend.app.analytics.executive import compute_executive_overview
from backend.app.core.config import OUTPUT_DIR
from backend.app.services.data_service import get_data_repository

PALETTE = ["#0f4c81", "#008080", "#d97706", "#dc2626", "#475569"]


def generate_static_dashboard(df: pd.DataFrame, kpis: dict, output_path: Path, is_synthetic: bool) -> None:
    """Render a 6-panel executive Matplotlib dashboard with consistent weighted margins."""
    sns.set_theme(style="whitegrid", font_scale=1.0)
    fig, axes = plt.subplots(2, 3, figsize=(18, 10.5))
    subtitle = "Synthetic Demo Dataset" if is_synthetic else "Sample Superstore Dataset"
    fig.suptitle(f"RetailIQ — Executive Sales & Profitability Dashboard ({subtitle})", fontsize=16, fontweight="bold", y=0.99)

    # 1. Total Sales by Category (with padded x-axis so labels never clip)
    cat_sum = df.groupby("Category")["Sales"].sum().sort_values()
    axes[0, 0].barh(cat_sum.index, cat_sum.values, color=PALETTE[: len(cat_sum)])
    axes[0, 0].set_title("Total Sales by Category")
    axes[0, 0].set_xlim(0, float(cat_sum.max()) * 1.22)
    axes[0, 0].xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x / 1e3:,.0f}K"))
    for i, v in enumerate(cat_sum.values):
        axes[0, 0].text(v + float(cat_sum.max()) * 0.02, i, f"${v:,.0f}", va="center", fontsize=9)

    # 2. Monthly Revenue Trend
    monthly = (
        df.assign(Period=df["Order_Date"].dt.to_period("M").dt.to_timestamp())
        .groupby("Period")["Sales"]
        .sum()
        .sort_index()
    )
    axes[0, 1].plot(monthly.index, monthly.values, color=PALETTE[0], linewidth=2, marker="o", markersize=3)
    axes[0, 1].fill_between(monthly.index, monthly.values, alpha=0.12, color=PALETTE[0])
    axes[0, 1].set_title("Monthly Revenue Trend")
    axes[0, 1].yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x / 1e3:,.0f}K"))
    plt.setp(axes[0, 1].xaxis.get_majorticklabels(), rotation=30, ha="right", fontsize=8)

    # 3. Weighted Profit Margin % by Region (consistent with overall weighted margin!)
    reg = df.groupby("Region", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    reg["Weighted_Margin"] = reg["Profit"] / reg["Sales"] * 100.0
    reg = reg.sort_values("Weighted_Margin", ascending=False)
    overall_w_margin = kpis["weighted_profit_margin"] or 0.0
    bars = axes[0, 2].bar(reg["Region"], reg["Weighted_Margin"], color=PALETTE[: len(reg)])
    axes[0, 2].set_title("Weighted Profit Margin % by Region")
    axes[0, 2].set_ylabel("Weighted Margin (%)")
    axes[0, 2].set_ylim(0, max(float(reg["Weighted_Margin"].max()), overall_w_margin) * 1.25)
    axes[0, 2].axhline(
        overall_w_margin,
        color="#334155",
        linestyle="--",
        linewidth=1.2,
        label=f"Overall Weighted Avg {overall_w_margin:.1f}%",
    )
    axes[0, 2].legend(fontsize=8)
    for bar, v in zip(bars, reg["Weighted_Margin"]):
        axes[0, 2].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.4,
            f"{v:.1f}%",
            ha="center",
            fontsize=9,
        )

    # 4. Discount Rate vs Profit Scatter
    sample = df.sample(min(1000, len(df)), random_state=42)
    sc = axes[1, 0].scatter(
        sample["Discount"] * 100.0,
        sample["Profit"],
        c=sample["Sales"],
        cmap="YlGnBu",
        alpha=0.55,
        s=18,
    )
    plt.colorbar(sc, ax=axes[1, 0], label="Sales ($)")
    axes[1, 0].axhline(0, color="#dc2626", linewidth=1.0, linestyle="--")
    axes[1, 0].set_title("Discount Rate (%) vs Transaction Profit")
    axes[1, 0].set_xlabel("Discount (%)")
    axes[1, 0].set_ylabel("Profit ($)")

    # 5. Revenue Share by Segment (Donut)
    seg = df.groupby("Segment")["Sales"].sum().sort_values(ascending=False)
    axes[1, 1].pie(
        seg.values,
        labels=seg.index,
        autopct="%1.1f%%",
        colors=PALETTE[: len(seg)],
        startangle=90,
        wedgeprops={"width": 0.52},
    )
    axes[1, 1].set_title("Revenue Share by Segment")

    # 6. Profit by Sub-Category (All Sub-Categories, Clearly Labeled)
    sub = df.groupby("Sub_Category")["Profit"].sum().sort_values()
    sub_colors = [PALETTE[1] if v >= 0 else PALETTE[3] for v in sub.values]
    axes[1, 2].barh(sub.index, sub.values, color=sub_colors)
    axes[1, 2].set_title("Total Profit by Sub-Category (All)")
    axes[1, 2].axvline(0, color="#475569", linewidth=0.9)
    axes[1, 2].xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x / 1e3:,.0f}K"))

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="RetailIQ Batch Analytics CLI")
    parser.add_argument(
        "--dataset",
        choices=["superstore_real", "synthetic_demo"],
        default="superstore_real",
        help="Built-in dataset to analyze (default: superstore_real).",
    )
    parser.add_argument("--csv", type=str, default=None, help="Optional path to custom CSV/Excel file.")
    args = parser.parse_args()

    repo = get_data_repository()
    if args.csv:
        state = repo.load_uploaded_file(Path(args.csv))
    else:
        state = repo.load_dataset(args.dataset)

    overview = compute_executive_overview(state.clean_df)
    kpis = overview["kpis"]

    print("=" * 64)
    print(f"  RETAILIQ — {state.dataset_name}")
    print("=" * 64)
    print(f"  Total Revenue          : ${kpis['total_revenue']:>12,.2f}")
    print(f"  Total Profit           : ${kpis['total_profit']:>12,.2f}")
    print(f"  Weighted Profit Margin :  {kpis['weighted_profit_margin']:>11.2f}%")
    print(f"  Unique Orders          :  {kpis['total_orders']:>11,}")
    print(f"  Transaction Line Items :  {kpis['line_items']:>11,}")
    print(f"  Average Order Value    : ${kpis['average_order_value']:>12,.2f}")
    print(f"  Unique Customers       :  {kpis['unique_customers']:>11,}")

    out_png = OUTPUT_DIR / "retail_dashboard.png"
    generate_static_dashboard(
        state.clean_df,
        kpis=kpis,
        output_path=out_png,
        is_synthetic=(state.dataset_type == "synthetic_demo"),
    )
    print(f"\n[OK] Static dashboard saved -> {out_png}")
    print("\n-- EVIDENCE-BASED INSIGHTS --")
    for ins in overview["insights"]:
        print(f"  * {ins}")


if __name__ == "__main__":
    main()
