"""Tests for chronological forecasting, leakage-free ML, and FastAPI endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app.forecasting.forecaster import run_sales_forecast
from backend.app.main import app
from backend.app.ml.loss_risk import LEAKAGE_COLUMNS, LossRiskModelService
from backend.app.services.data_service import _clean_and_validate, generate_synthetic_demo_df

client = TestClient(app)


def test_forecasting_chronological_split():
    raw = generate_synthetic_demo_df(n=800, seed=42)
    state = _clean_and_validate(raw, "syn", "Synthetic", "synthetic_demo", "test")
    fc = run_sales_forecast(state.clean_df, horizon_months=6, test_months=6)
    assert fc["available"] is True
    assert fc["split_summary"]["test_months"] == 6
    assert fc["split_summary"]["val_months"] >= 2
    assert len(fc["forecast"]) == 6
    assert len(fc["leaderboard"]) >= 4
    assert all("val_wape_pct" in row for row in fc["leaderboard"])


def test_ml_leakage_prevention_and_prediction():
    raw = generate_synthetic_demo_df(n=500, seed=42)
    state = _clean_and_validate(raw, "syn", "Synthetic", "synthetic_demo", "test")
    svc = LossRiskModelService()
    summary = svc.train_and_evaluate(state.clean_df, dataset_key="test:500", is_synthetic=True)
    assert summary["available"] is True
    assert not (set(summary["features_used"]) & LEAKAGE_COLUMNS)

    pred = svc.predict_single_order(
        state.clean_df,
        dataset_key="test:500",
        is_synthetic=True,
        payload={
            "category": "Furniture",
            "sub_category": "Tables",
            "segment": "Consumer",
            "region": "West",
            "ship_mode": "Standard Class",
            "sales": 300.0,
            "quantity": 2,
            "discount": 0.40,
            "order_month": 11,
        },
    )
    assert pred["available"] is True
    assert 0.0 <= pred["loss_probability"] <= 1.0


def test_api_endpoints_and_reports(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "healthy"

    r_info = client.get("/api/dataset/info")
    assert r_info.status_code == 200
    assert r_info.json()["row_count"] > 0

    r_qual = client.get("/api/dataset/quality")
    assert r_qual.status_code == 200
    assert r_qual.json()["clean_records"] > 0

    r_exec = client.get("/api/analytics/executive")
    assert r_exec.status_code == 200
    assert r_exec.json()["kpis"]["total_orders"] > 0

    r_sql = client.post("/api/sql/execute", json={"query": "SELECT COUNT(*) AS cnt FROM retail_transactions", "limit": 10})
    assert r_sql.status_code == 200
    assert r_sql.json()["rows"][0]["cnt"] > 0

    r_bad_sql = client.post("/api/sql/execute", json={"query": "DROP TABLE retail_transactions", "limit": 10})
    assert r_bad_sql.status_code == 400

    r_ai = client.post("/api/ai/ask", json={"question": "Why is profitability declining?", "filters": {}})
    assert r_ai.status_code == 200
    assert r_ai.json()["mode"] in ("deterministic", "deterministic_fallback", "gemini")

    for fmt in ("csv", "excel", "pdf"):
        r_rep = client.get(f"/api/reports/export?format={fmt}")
        assert r_rep.status_code == 200
        assert len(r_rep.content) > 100
