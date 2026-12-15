"""Statistical Analytics Laboratory: correlations, confidence intervals, hypothesis tests, decomposition."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.seasonal import seasonal_decompose


def _confidence_interval_mean(series: pd.Series, confidence: float = 0.95) -> dict[str, float] | None:
    """Compute t-distribution confidence interval for the sample mean."""
    clean = series.dropna()
    n = len(clean)
    if n < 2:
        return None
    mean = float(clean.mean())
    se = float(stats.sem(clean))
    if se == 0:
        return {"mean": round(mean, 2), "lower": round(mean, 2), "upper": round(mean, 2), "n": n}
    h = float(se * stats.t.ppf((1 + confidence) / 2.0, n - 1))
    return {"mean": round(mean, 2), "lower": round(mean - h, 2), "upper": round(mean + h, 2), "n": n}


def compute_statistical_lab(df: pd.DataFrame) -> dict[str, Any]:
    """Run descriptive statistics, correlations, hypothesis tests, and time-series decomposition."""
    if df.empty:
        return {"available": False, "reason": "Dataset is empty."}

    has_profit = "Profit" in df.columns and df["Profit"].notna().any()
    has_discount = "Discount" in df.columns and df["Discount"].notna().any()

    # 1. Descriptive statistics & 95% CIs
    numeric_cols = [c for c in ("Sales", "Profit", "Discount", "Quantity") if c in df.columns and df[c].notna().any()]
    descriptives = []
    for col in numeric_cols:
        s = df[col].dropna()
        ci = _confidence_interval_mean(s)
        descriptives.append(
            {
                "metric": col,
                "count": int(len(s)),
                "mean": round(float(s.mean()), 4),
                "std": round(float(s.std(ddof=1)), 4) if len(s) > 1 else 0.0,
                "median": round(float(s.median()), 4),
                "iqr": round(float(s.quantile(0.75) - s.quantile(0.25)), 4),
                "min": round(float(s.min()), 4),
                "max": round(float(s.max()), 4),
                "skewness": round(float(s.skew()), 3) if len(s) > 2 else 0.0,
                "ci_95": ci,
            }
        )

    # 2. Correlations (Pearson & Spearman)
    correlations: list[dict[str, Any]] = []
    pairs = [("Discount", "Profit"), ("Sales", "Profit"), ("Quantity", "Sales"), ("Discount", "Sales")]
    for x_col, y_col in pairs:
        if x_col in df.columns and y_col in df.columns:
            sub = df[[x_col, y_col]].dropna()
            if len(sub) >= 10 and sub[x_col].nunique() > 1 and sub[y_col].nunique() > 1:
                pr, pp = stats.pearsonr(sub[x_col], sub[y_col])
                sr, sp = stats.spearmanr(sub[x_col], sub[y_col])
                correlations.append(
                    {
                        "pair": f"{x_col} vs {y_col}",
                        "n": int(len(sub)),
                        "pearson_r": round(float(pr), 4),
                        "pearson_p": float(f"{pp:.3e}"),
                        "spearman_rho": round(float(sr), 4),
                        "spearman_p": float(f"{sp:.3e}"),
                    }
                )

    # 3. Hypothesis Tests
    tests: list[dict[str, Any]] = []

    # Test A: Discounted vs Non-Discounted Profit
    if has_profit and has_discount:
        no_disc = df.loc[df["Discount"] == 0, "Profit"].dropna()
        disc = df.loc[df["Discount"] > 0, "Profit"].dropna()
        if len(no_disc) >= 15 and len(disc) >= 15:
            t_stat, t_p = stats.ttest_ind(no_disc, disc, equal_var=False)
            u_stat, u_p = stats.mannwhitneyu(no_disc, disc, alternative="two-sided")
            # Cohen's d
            pooled_sd = np.sqrt(((no_disc.std(ddof=1) ** 2) + (disc.std(ddof=1) ** 2)) / 2.0)
            cohens_d = float((no_disc.mean() - disc.mean()) / pooled_sd) if pooled_sd > 0 else 0.0

            tests.append(
                {
                    "id": "discount_vs_profit",
                    "test_name": "Welch's t-test & Mann-Whitney U (Discounted vs. Non-Discounted Profit)",
                    "business_question": "Do discounted line items differ significantly in profit from full-price (0% discount) line items?",
                    "null_hypothesis": "Mean/distribution of Profit is identical for 0%-discount and >0%-discount transactions.",
                    "alternative_hypothesis": "Profit differs between 0%-discount and >0%-discount transactions.",
                    "sample_size": f"n_no_disc={len(no_disc):,}, n_disc={len(disc):,}",
                    "assumptions": "Welch's t-test does not assume equal variances; Mann-Whitney U is included as a nonparametric check for skewed profit distributions.",
                    "test_statistic": f"t={t_stat:.3f} (Welch), U={u_stat:,.0f} (Mann-Whitney)",
                    "p_value": float(f"{u_p:.3e}"),
                    "effect_size": f"Cohen's d = {cohens_d:.3f}",
                    "interpretation": (
                        f"Non-discounted items average ${no_disc.mean():,.2f} profit vs ${disc.mean():,.2f} for discounted items. "
                        + ("Difference is statistically significant (p < 0.05)." if u_p < 0.05 else "No statistically significant difference detected (p >= 0.05).")
                    ),
                    "limitations": "Large sample sizes make tiny differences statistically significant; evaluate Cohen's d and business margin impact rather than p-value alone.",
                }
            )

    # Test B: Regional Profit Differences (Kruskal-Wallis nonparametric test)
    if has_profit and "Region" in df.columns and df["Region"].nunique() >= 2:
        groups = [g["Profit"].dropna().values for _, g in df.groupby("Region") if len(g["Profit"].dropna()) >= 10]
        if len(groups) >= 2:
            h_stat, kw_p = stats.kruskal(*groups)
            n_tot = sum(len(g) for g in groups)
            eps_sq = max(0.0, float((h_stat - len(groups) + 1) / (n_tot - len(groups)))) if n_tot > len(groups) else 0.0
            tests.append(
                {
                    "id": "region_profit_kw",
                    "test_name": "Kruskal-Wallis H-test (Profit Across Regions)",
                    "business_question": "Are there statistically significant differences in transaction profit distributions across regions?",
                    "null_hypothesis": "All regions share the same transaction profit distribution.",
                    "alternative_hypothesis": "At least one region's profit distribution differs.",
                    "sample_size": f"n={n_tot:,} across {len(groups)} regions",
                    "assumptions": "Nonparametric alternative to one-way ANOVA; does not assume normality of profit.",
                    "test_statistic": f"H={h_stat:.3f}",
                    "p_value": float(f"{kw_p:.3e}"),
                    "effect_size": f"Epsilon-squared = {eps_sq:.4f}",
                    "interpretation": (
                        "Regional profit distributions differ significantly (p < 0.05), though small epsilon-squared indicates modest per-transaction variance explained by region alone."
                        if kw_p < 0.05
                        else "No statistically significant difference in transaction profit distributions across regions (p >= 0.05)."
                    ),
                    "limitations": "Tests line-item profit distributions rather than aggregate weighted regional margins.",
                }
            )

    # Test C: Category Sales Differences (Kruskal-Wallis)
    if "Category" in df.columns and df["Category"].nunique() >= 2:
        c_groups = [g["Sales"].dropna().values for _, g in df.groupby("Category") if len(g["Sales"].dropna()) >= 10]
        if len(c_groups) >= 2:
            h_stat, kw_p = stats.kruskal(*c_groups)
            n_tot = sum(len(g) for g in c_groups)
            eps_sq = max(0.0, float((h_stat - len(c_groups) + 1) / (n_tot - len(c_groups)))) if n_tot > len(c_groups) else 0.0
            tests.append(
                {
                    "id": "category_sales_kw",
                    "test_name": "Kruskal-Wallis H-test (Order-Line Sales Across Categories)",
                    "business_question": "Do transaction sales values differ significantly across product categories?",
                    "null_hypothesis": "Sales distributions are equal across all categories.",
                    "alternative_hypothesis": "At least one category has a different sales distribution.",
                    "sample_size": f"n={n_tot:,} across {len(c_groups)} categories",
                    "assumptions": "Nonparametric rank-based test suitable for right-skewed retail sales.",
                    "test_statistic": f"H={h_stat:.3f}",
                    "p_value": float(f"{kw_p:.3e}"),
                    "effect_size": f"Epsilon-squared = {eps_sq:.4f}",
                    "interpretation": (
                        "Sales values differ significantly across categories (p < 0.05)."
                        if kw_p < 0.05
                        else "No statistically significant difference in sales across categories (p >= 0.05)."
                    ),
                    "limitations": "Reflects line-item ticket size differences, not total category volume.",
                }
            )

    # 4. Time-Series Seasonal Decomposition (requires >= 24 monthly points)
    decomposition: dict[str, Any] = {"available": False, "reason": "Requires >= 24 monthly periods."}
    monthly_s = df.set_index("Order_Date")["Sales"].resample("MS").sum().dropna()
    if len(monthly_s) >= 24:
        res = seasonal_decompose(monthly_s, model="additive", period=12, extrapolate_trend="freq")
        decomposition = {
            "available": True,
            "periods": [d.strftime("%Y-%m") for d in monthly_s.index],
            "observed": [round(float(v), 2) for v in res.observed.values],
            "trend": [round(float(v), 2) for v in res.trend.values],
            "seasonal": [round(float(v), 2) for v in res.seasonal.values],
            "residual": [round(float(v), 2) for v in res.resid.values],
        }

    return {
        "available": True,
        "descriptives": descriptives,
        "correlations": correlations,
        "hypothesis_tests": tests,
        "decomposition": decomposition,
    }
