"""Tests for RFM customer segmentation, DuckDB SQL safety, and saved SQL queries."""

from __future__ import annotations

import pandas as pd
import pytest

from backend.app.analytics.customer import compute_customer_intelligence
from backend.app.database.duckdb_engine import (
    SAVED_SQL_QUERIES,
    execute_readonly_query,
    validate_readonly_sql,
)
from backend.app.services.data_service import generate_synthetic_demo_df, _clean_and_validate


def test_rfm_handles_ties_and_counts():
    df = pd.DataFrame(
        {
            "Order_ID": ["O1", "O2", "O3", "O4"],
            "Order_Date": pd.to_datetime(["2024-01-01", "2024-02-01", "2024-03-01", "2024-03-10"]),
            "Customer_ID": ["C1", "C1", "C2", "C3"],
            "Sales": [500.0, 500.0, 200.0, 200.0],
            "Profit": [100.0, 100.0, 20.0, 20.0],
        }
    )
    res = compute_customer_intelligence(df)
    assert res["available"] is True
    assert res["summary"]["unique_customers"] == 3
    assert res["summary"]["repeat_customers"] == 1


@pytest.mark.parametrize(
    "malicious_sql",
    [
        "DROP TABLE retail_transactions",
        "DELETE FROM retail_transactions WHERE 1=1",
        "INSERT INTO retail_transactions VALUES (1)",
        "SELECT * FROM read_csv_auto('secret.csv')",
        "COPY (SELECT * FROM retail_transactions) TO 'out.csv'",
        "SELECT 1; DROP TABLE retail_transactions;",
        "PRAGMA show_tables;",
    ],
)
def test_sql_safety_blocks_dangerous_queries(malicious_sql: str):
    with pytest.raises(ValueError):
        validate_readonly_sql(malicious_sql)


def test_all_saved_sql_queries_execute_cleanly():
    raw = generate_synthetic_demo_df(n=400, seed=42)
    state = _clean_and_validate(raw, "syn", "Synthetic", "synthetic_demo", "test")
    for item in SAVED_SQL_QUERIES:
        res = execute_readonly_query(state.clean_df, item["sql"], limit=50)
        assert res["row_count"] >= 0
        assert res["execution_time_ms"] >= 0.0
