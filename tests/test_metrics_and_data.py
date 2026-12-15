"""Unit tests for metric definitions, data ingestion, validation, and filtering."""

from __future__ import annotations

import pandas as pd
import pytest

from backend.app.core.metrics import (
    compute_core_kpis,
    compute_period_growth,
    compute_weighted_margin,
)
from backend.app.services.data_service import _clean_and_validate, apply_filters


def test_weighted_vs_unweighted_margin_exact_fixture():
    """Verify weighted margin = SUM(Profit)/SUM(Sales)*100, distinct from unweighted line average."""
    df = pd.DataFrame(
        {
            "Order_ID": ["O1", "O1", "O2"],
            "Order_Date": pd.to_datetime(["2024-01-05", "2024-01-05", "2024-01-10"]),
            "Customer_ID": ["C1", "C1", "C2"],
            "Sales": [1000.0, 100.0, 100.0],
            "Profit": [100.0, 50.0, -30.0],
            "Quantity": [2, 1, 1],
            "Discount": [0.0, 0.0, 0.3],
        }
    )
    kpis = compute_core_kpis(df)
    # Total Sales = 1200, Total Profit = 120 -> Weighted Margin = 10.0%
    assert kpis["total_revenue"] == 1200.0
    assert kpis["total_profit"] == 120.0
    assert kpis["weighted_profit_margin"] == 10.0
    # Unweighted line margins: 10%, 50%, -30% -> mean = 10.0% here; test asymmetric case:
    df2 = pd.DataFrame(
        {
            "Order_ID": ["O1", "O2"],
            "Order_Date": pd.to_datetime(["2024-01-05", "2024-01-10"]),
            "Sales": [1000.0, 10.0],
            "Profit": [100.0, 5.0],
        }
    )
    kpis2 = compute_core_kpis(df2)
    assert kpis2["weighted_profit_margin"] == round(105.0 / 1010.0 * 100.0, 2)  # 10.40%
    assert kpis2["unweighted_transaction_margin"] == 30.0  # (10% + 50%) / 2
    assert kpis["total_orders"] == 2
    assert kpis["line_items"] == 3
    assert kpis["average_order_value"] == 600.0


def test_weighted_margin_zero_revenue():
    assert compute_weighted_margin(50.0, 0.0) is None
    assert compute_weighted_margin(None, 100.0) is None


def test_incomplete_period_growth_excluded():
    """Verify partial latest month is excluded when comparing full periods."""
    df = pd.DataFrame(
        {
            "Order_ID": ["O1", "O2", "O3"],
            "Order_Date": pd.to_datetime(["2024-01-15", "2024-02-20", "2024-03-05"]),
            "Sales": [1000.0, 1500.0, 200.0],
        }
    )
    growth = compute_period_growth(df)
    assert growth["available"] is True
    assert growth["latest_period_partial"] is True
    assert growth["current_period"] == "2024-02"
    assert growth["previous_period"] == "2024-01"
    assert growth["revenue_growth_pct"] == 50.0


def test_invalid_schema_raises():
    bad_df = pd.DataFrame({"Foo": [1, 2], "Bar": [3, 4]})
    with pytest.raises(ValueError, match="missing required columns"):
        _clean_and_validate(bad_df, "bad", "Bad", "uploaded_real", "test")


def test_preserves_negative_sales_and_filters_empty():
    raw = pd.DataFrame(
        {
            "Order ID": ["O1", "O2"],
            "Order Date": ["2024-01-10", "2024-02-10"],
            "Category": ["Technology", "Furniture"],
            "Sales": [200.0, -50.0],
            "Profit": [40.0, -15.0],
        }
    )
    state = _clean_and_validate(raw, "t", "Test", "uploaded_real", "test")
    assert len(state.clean_df) == 2
    assert state.quality_report["negative_sales_records"] == 1

    empty = apply_filters(state.clean_df, categories=["NonExistent"])
    assert empty.empty
    kpis = compute_core_kpis(empty)
    assert kpis["total_revenue"] == 0.0
    assert kpis["total_orders"] == 0
