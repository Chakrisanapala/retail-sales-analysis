"""
=============================================================
 Retail Sales Analytics & Business Insights Dashboard
=============================================================
Author  : Sanapala Chakradhar
Dataset : Superstore Sales (UCI / Kaggle) — synthetic version generated below
Tools   : Python · Pandas · NumPy · Matplotlib · Seaborn · Plotly
=============================================================

Business Questions Answered
----------------------------
1. Which product categories drive the most revenue and profit?
2. How do sales trend over time (monthly / quarterly)?
3. Which regions perform best, and where is there improvement potential?
4. What is the relationship between discount rate and profitability?
5. Who are the top customers and what segments contribute most?

Run:  python retail_sales_analysis.py
Outputs saved to  ./output/
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
import os

warnings.filterwarnings("ignore")
os.makedirs("output", exist_ok=True)

# ── Seaborn theme ─────────────────────────────────────────────
sns.set_theme(style="whitegrid", palette="muted", font_scale=1.1)
PALETTE = ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D", "#3B1F2B"]

# ══════════════════════════════════════════════════════════════
# 1. DATA GENERATION
#    Generates 5 000 realistic retail transactions (2021-2024)
# ══════════════════════════════════════════════════════════════

np.random.seed(42)
n = 5_000

categories   = ["Technology", "Furniture", "Office Supplies"]
sub_cats     = {
    "Technology"      : ["Phones", "Laptops", "Accessories", "Copiers"],
    "Furniture"       : ["Chairs", "Tables", "Bookcases", "Furnishings"],
    "Office Supplies" : ["Binders", "Paper", "Storage", "Appliances"],
}
segments     = ["Consumer", "Corporate", "Home Office"]
regions      = ["West", "East", "Central", "South"]
ship_modes   = ["Standard Class", "Second Class", "First Class", "Same Day"]

cat_choice   = np.random.choice(categories, n, p=[0.35, 0.30, 0.35])
sub_choice   = [np.random.choice(sub_cats[c]) for c in cat_choice]

base_sales   = {"Technology": 450, "Furniture": 350, "Office Supplies": 120}
base_profit  = {"Technology": 0.18, "Furniture": 0.10, "Office Supplies": 0.22}

sales_vals   = np.array([
    max(10, np.random.lognormal(np.log(base_sales[c]), 0.7))
    for c in cat_choice
])
discount     = np.random.choice([0, 0.10, 0.20, 0.30, 0.40, 0.50],
                                n, p=[0.45, 0.20, 0.15, 0.10, 0.07, 0.03])
profit_ratio = np.array([base_profit[c] for c in cat_choice])
profit_vals  = sales_vals * (profit_ratio - discount * 1.2)

start = pd.Timestamp("2021-01-01")
end   = pd.Timestamp("2024-12-31")
dates = pd.to_datetime(
    np.random.randint(start.value, end.value, n)
)

df = pd.DataFrame({
    "Order_Date"    : dates,
    "Category"      : cat_choice,
    "Sub_Category"  : sub_choice,
    "Segment"       : np.random.choice(segments, n, p=[0.50, 0.30, 0.20]),
    "Region"        : np.random.choice(regions,   n, p=[0.32, 0.30, 0.22, 0.16]),
    "Ship_Mode"     : np.random.choice(ship_modes, n, p=[0.60, 0.20, 0.15, 0.05]),
    "Sales"         : sales_vals.round(2),
    "Quantity"      : np.random.randint(1, 15, n),
    "Discount"      : discount,
    "Profit"        : profit_vals.round(2),
    "Customer_ID"   : [f"CUST-{np.random.randint(1000,3000):04d}" for _ in range(n)],
})
df["Year"]    = df["Order_Date"].dt.year
df["Month"]   = df["Order_Date"].dt.to_period("M").astype(str)
df["Quarter"] = df["Order_Date"].dt.to_period("Q").astype(str)
df["Profit_Margin"] = (df["Profit"] / df["Sales"] * 100).round(2)

print("=" * 60)
print("  RETAIL SALES ANALYTICS — DATASET OVERVIEW")
print("=" * 60)
print(df.describe(include="all").T[["count","mean","min","max"]].to_string())

# ══════════════════════════════════════════════════════════════
# 2. KPI SUMMARY
# ══════════════════════════════════════════════════════════════

total_sales    = df["Sales"].sum()
total_profit   = df["Profit"].sum()
avg_margin     = df["Profit_Margin"].mean()
num_orders     = len(df)
num_customers  = df["Customer_ID"].nunique()

print("\n── KEY PERFORMANCE INDICATORS ──────────────────────────")
print(f"  Total Revenue   : ₹{total_sales:>12,.0f}")
print(f"  Total Profit    : ₹{total_profit:>12,.0f}")
print(f"  Avg Margin      :  {avg_margin:>11.1f}%")
print(f"  Total Orders    :  {num_orders:>11,}")
print(f"  Unique Customers:  {num_customers:>11,}")

# ══════════════════════════════════════════════════════════════
# 3. VISUALISATIONS  (Matplotlib / Seaborn)
# ══════════════════════════════════════════════════════════════

fig, axes = plt.subplots(2, 3, figsize=(18, 11))
fig.suptitle("Retail Sales Analytics Dashboard", fontsize=18, fontweight="bold", y=1.01)

# --- 3a. Sales by Category (Bar) ---
cat_sum = df.groupby("Category")["Sales"].sum().sort_values()
axes[0, 0].barh(cat_sum.index, cat_sum.values, color=PALETTE[:3])
axes[0, 0].set_title("Total Sales by Category")
axes[0, 0].xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x/1e6:.1f}M"))
for i, v in enumerate(cat_sum.values):
    axes[0, 0].text(v + 5000, i, f"₹{v/1e6:.1f}M", va="center", fontsize=9)

# --- 3b. Monthly Revenue Trend ---
monthly = df.groupby("Month")["Sales"].sum().reset_index()
monthly["Month"] = pd.to_datetime(monthly["Month"])
monthly = monthly.sort_values("Month")
axes[0, 1].plot(monthly["Month"], monthly["Sales"], color=PALETTE[0], linewidth=2, marker="o", markersize=3)
axes[0, 1].fill_between(monthly["Month"], monthly["Sales"], alpha=0.15, color=PALETTE[0])
axes[0, 1].set_title("Monthly Revenue Trend (2021-2024)")
axes[0, 1].set_xlabel("")
axes[0, 1].yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x/1e3:.0f}K"))
plt.setp(axes[0, 1].xaxis.get_majorticklabels(), rotation=30, ha="right", fontsize=8)

# --- 3c. Profit Margin by Region ---
region_data = df.groupby("Region").agg(Sales=("Sales","sum"), Profit=("Profit","sum")).reset_index()
region_data["Margin"] = region_data["Profit"] / region_data["Sales"] * 100
bars = axes[0, 2].bar(region_data["Region"], region_data["Margin"],
                      color=[PALETTE[i] for i in range(len(region_data))])
axes[0, 2].set_title("Profit Margin % by Region")
axes[0, 2].set_ylabel("Margin (%)")
axes[0, 2].axhline(avg_margin, color="gray", linestyle="--", linewidth=1, label=f"Avg {avg_margin:.1f}%")
axes[0, 2].legend(fontsize=8)
for bar, v in zip(bars, region_data["Margin"]):
    axes[0, 2].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                    f"{v:.1f}%", ha="center", fontsize=9)

# --- 3d. Discount vs Profit Scatter ---
sample = df.sample(800, random_state=1)
sc = axes[1, 0].scatter(sample["Discount"], sample["Profit"],
                        c=sample["Sales"], cmap="YlOrRd", alpha=0.5, s=20)
plt.colorbar(sc, ax=axes[1, 0], label="Sales (₹)")
axes[1, 0].axhline(0, color="red", linewidth=0.8, linestyle="--")
axes[1, 0].set_title("Discount Rate vs Profit")
axes[1, 0].set_xlabel("Discount Rate")
axes[1, 0].set_ylabel("Profit (₹)")

# --- 3e. Sales by Segment (Donut) ---
seg = df.groupby("Segment")["Sales"].sum()
wedges, texts, autotexts = axes[1, 1].pie(
    seg.values, labels=seg.index, autopct="%1.1f%%",
    colors=PALETTE[:3], startangle=90,
    wedgeprops=dict(width=0.55))
axes[1, 1].set_title("Revenue Share by Segment")

# --- 3f. Top 10 Sub-Categories ---
sub = df.groupby("Sub_Category")["Profit"].sum().sort_values().tail(10)
colors = [PALETTE[2] if v > 0 else PALETTE[3] for v in sub.values]
axes[1, 2].barh(sub.index, sub.values, color=colors)
axes[1, 2].set_title("Profit by Sub-Category (Top 10)")
axes[1, 2].axvline(0, color="gray", linewidth=0.8)
axes[1, 2].xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x/1e3:.0f}K"))

plt.tight_layout()
plt.savefig("output/retail_dashboard.png", dpi=150, bbox_inches="tight")
plt.close()
print("\n[✓] Static dashboard saved → output/retail_dashboard.png")

# ══════════════════════════════════════════════════════════════
# 4. INTERACTIVE PLOTLY DASHBOARD
# ══════════════════════════════════════════════════════════════

quarterly = df.groupby(["Quarter", "Category"]).agg(
    Sales=("Sales","sum"), Profit=("Profit","sum")).reset_index()
quarterly = quarterly.sort_values("Quarter")

fig_plotly = make_subplots(
    rows=2, cols=2,
    subplot_titles=["Quarterly Sales by Category", "Regional Sales Heatmap",
                    "Ship Mode Distribution", "Yearly Growth"],
    specs=[[{"type":"scatter"}, {"type":"bar"}],
           [{"type":"pie"},    {"type":"bar"}]]
)

for cat, color in zip(categories, PALETTE):
    d = quarterly[quarterly["Category"] == cat]
    fig_plotly.add_trace(go.Scatter(
        x=d["Quarter"], y=d["Sales"], name=cat,
        mode="lines+markers", line=dict(color=color, width=2)
    ), row=1, col=1)

reg_seg = df.groupby(["Region","Segment"])["Sales"].sum().reset_index()
for seg, color in zip(segments, PALETTE[1:]):
    d = reg_seg[reg_seg["Segment"] == seg]
    fig_plotly.add_trace(go.Bar(
        x=d["Region"], y=d["Sales"], name=seg,
        marker_color=color
    ), row=1, col=2)

ship = df["Ship_Mode"].value_counts()
fig_plotly.add_trace(go.Pie(
    labels=ship.index, values=ship.values,
    hole=0.45, showlegend=False
), row=2, col=1)

yr = df.groupby("Year")["Sales"].sum().reset_index()
yr["YoY"] = yr["Sales"].pct_change() * 100
fig_plotly.add_trace(go.Bar(
    x=yr["Year"].astype(str), y=yr["Sales"], name="Annual Sales",
    marker_color=PALETTE[0], text=yr["YoY"].apply(lambda x: f"+{x:.1f}%" if pd.notna(x) else ""),
    textposition="outside"
), row=2, col=2)

fig_plotly.update_layout(
    title_text="<b>Interactive Retail Sales Dashboard</b>",
    height=700, template="plotly_white", showlegend=True
)
fig_plotly.write_html("output/interactive_dashboard.html")
print("[✓] Interactive dashboard saved → output/interactive_dashboard.html")

# ══════════════════════════════════════════════════════════════
# 5. INSIGHTS REPORT
# ══════════════════════════════════════════════════════════════

best_cat   = df.groupby("Category")["Sales"].sum().idxmax()
best_region= df.groupby("Region")["Profit_Margin"].mean().idxmax()
worst_disc = df[df["Discount"] >= 0.40]["Profit"].mean()
normal_prof= df[df["Discount"] == 0]["Profit"].mean()

print("\n── BUSINESS INSIGHTS ────────────────────────────────────")
print(f"  • Top revenue category     : {best_cat}")
print(f"  • Most profitable region   : {best_region}")
print(f"  • Avg profit @  0% discount: ₹{normal_prof:,.0f}")
print(f"  • Avg profit @ 40%+ discount: ₹{worst_disc:,.0f}  ← HIGH RISK")
print(f"  • Discounts ≥30% turn     {(df[df['Discount']>=0.30]['Profit']<0).mean()*100:.0f}% of orders unprofitable")
print("\n[✓] All outputs saved to ./output/")
