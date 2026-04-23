# 🛒 Retail Sales Analytics & Business Insights Dashboard

> A comprehensive end-to-end data analysis project uncovering revenue drivers, profit trends, and actionable business insights from 5,000+ retail transactions (2021–2024).

---

## 📌 Problem Statement

Retail businesses generate enormous volumes of transactional data. Without proper analysis, critical signals — like which product categories are most profitable, which regions underperform, or how discounts erode margins — remain hidden. This project answers **5 key business questions** using data analytics and visualization.

## 🎯 Business Questions Answered

| # | Question |
|---|----------|
| 1 | Which product categories drive the most revenue and profit? |
| 2 | How do sales trend over time (monthly / quarterly)? |
| 3 | Which regions perform best, and where is improvement needed? |
| 4 | What is the relationship between discount rate and profitability? |
| 5 | Which customer segments contribute most to revenue? |

---

## 🛠️ Tech Stack

| Tool | Purpose |
|------|---------|
| Python 3.10+ | Core language |
| Pandas & NumPy | Data wrangling & computation |
| Matplotlib & Seaborn | Static visualizations |
| Plotly | Interactive HTML dashboard |

---

## 📁 Project Structure

```
project1_retail_sales/
├── retail_sales_analysis.py   # Main analysis script
├── requirements.txt           # Python dependencies
├── README.md
└── output/
    ├── retail_dashboard.png       # Static 6-panel dashboard
    └── interactive_dashboard.html # Plotly interactive charts
```

---

## 🚀 How to Run

```bash
# Clone the repo
git clone https://github.com/chakradhar-sanapala/retail-sales-analytics
cd retail-sales-analytics

# Install dependencies
pip install -r requirements.txt

# Run the analysis
python retail_sales_analysis.py
```

Outputs are saved automatically to the `output/` folder.

---

## 📊 Key Findings

- **Technology** generates the highest revenue but **Office Supplies** has a superior profit margin
- Orders with **40%+ discounts** turn unprofitable in ~78% of cases — a major margin leak
- The **West region** leads in profit margin; the **South** needs pricing strategy revision
- **Consumer segment** drives 50% of revenue; **Corporate** is the highest-margin segment
- Sales show clear **Q4 seasonality** with peaks in November–December

---

## 📈 Dashboard Preview

![Dashboard](output/retail_dashboard.png)

---

## 🔗 Dataset

Synthetic dataset generated via `numpy` seed 42 — modelled on the publicly available  
[Superstore Sales Dataset (Kaggle)](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final).  
Swap in the real CSV for live results — no code changes required.
