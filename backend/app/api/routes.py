"""API endpoints for RetailIQ."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response

from backend.app.analytics.customer import compute_customer_intelligence
from backend.app.analytics.executive import compute_executive_overview, compute_sales_intelligence
from backend.app.analytics.pricing import compute_pricing_intelligence, simulate_pricing_scenario
from backend.app.analytics.product import compute_product_intelligence
from backend.app.analytics.statistics import compute_statistical_lab
from backend.app.core.config import RAW_DATA_DIR, UPLOADS_DIR, get_gemini_api_key, get_settings
from backend.app.database.duckdb_engine import (
    SAVED_SQL_QUERIES,
    execute_readonly_query,
    get_schema_preview,
)
from backend.app.forecasting.forecaster import run_sales_forecast
from backend.app.ml.loss_risk import get_loss_risk_service
from backend.app.schemas.models import (
    AIAnalystRequest,
    DatasetSwitchRequest,
    ForecastRequest,
    LossRiskPredictRequest,
    PricingSimulationRequest,
    SQLQueryRequest,
)
from backend.app.services.ai_analyst import answer_business_question
from backend.app.services.data_service import (
    apply_filters,
    get_data_repository,
    get_filter_options,
)
from backend.app.services.report_service import (
    export_excel_workbook,
    export_filtered_csv,
    export_pdf_report,
)

logger = logging.getLogger("retailiq.api")
router = APIRouter(prefix="/api")


def _parse_csv_param(val: str | None) -> list[str]:
    if not val:
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


def _get_filtered_df(
    start_date: str | None,
    end_date: str | None,
    categories: str | None,
    regions: str | None,
    segments: str | None,
):
    repo = get_data_repository()
    state = repo.get_state()
    cat_list = _parse_csv_param(categories)
    reg_list = _parse_csv_param(regions)
    seg_list = _parse_csv_param(segments)
    filtered = apply_filters(
        state.clean_df,
        start_date=start_date,
        end_date=end_date,
        categories=cat_list,
        regions=reg_list,
        segments=seg_list,
    )
    filter_summary = {
        "start_date": start_date,
        "end_date": end_date,
        "categories": cat_list,
        "regions": reg_list,
        "segments": seg_list,
        "filtered_rows": int(len(filtered)),
    }
    return state, filtered, filter_summary


@router.get("/health")
def health_check() -> dict[str, Any]:
    """Health check endpoint."""
    settings = get_settings()
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "gemini_configured": bool(get_gemini_api_key()),
    }


@router.get("/dataset/info")
def dataset_info() -> dict[str, Any]:
    """Return active dataset metadata, filter options, and supported capabilities."""
    state = get_data_repository().get_state()
    return {
        "dataset_id": state.dataset_id,
        "dataset_name": state.dataset_name,
        "dataset_type": state.dataset_type,
        "is_synthetic": state.dataset_type == "synthetic_demo",
        "currency_symbol": state.currency_symbol,
        "real_dataset_available": (RAW_DATA_DIR / "sample_superstore.csv").exists(),
        "capabilities": state.capabilities,
        "filter_options": get_filter_options(state.clean_df),
        "metadata": state.metadata,
        "row_count": int(len(state.clean_df)),
    }


@router.post("/dataset/switch")
def switch_dataset(req: DatasetSwitchRequest) -> dict[str, Any]:
    """Switch active dataset between superstore_real, synthetic_demo, or uploaded."""
    try:
        state = get_data_repository().load_dataset(req.dataset_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "status": "ok",
        "dataset_id": state.dataset_id,
        "dataset_name": state.dataset_name,
        "dataset_type": state.dataset_type,
        "is_synthetic": state.dataset_type == "synthetic_demo",
        "capabilities": state.capabilities,
        "filter_options": get_filter_options(state.clean_df),
        "row_count": int(len(state.clean_df)),
    }


@router.post("/dataset/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    column_mapping: str | None = Form(default=None),
) -> dict[str, Any]:
    """Upload a custom CSV or Excel retail transaction file."""
    settings = get_settings()
    filename = Path(file.filename or "uploaded.csv").name
    suffix = Path(filename).suffix.lower()
    if suffix not in {".csv", ".xlsx", ".xls"}:
        raise HTTPException(status_code=400, detail="Only .csv, .xlsx, and .xls files are supported.")

    content = await file.read()
    max_bytes = settings.retailiq_max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.retailiq_max_upload_mb} MB.",
        )

    safe_path = UPLOADS_DIR / filename
    safe_path.write_bytes(content)

    parsed_mapping: dict[str, str] | None = None
    if column_mapping:
        try:
            parsed_mapping = json.loads(column_mapping)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="Invalid column_mapping JSON.") from exc

    try:
        state = get_data_repository().load_uploaded_file(safe_path, custom_mapping=parsed_mapping)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse uploaded dataset: {exc}") from exc

    return {
        "status": "ok",
        "dataset_id": state.dataset_id,
        "dataset_name": state.dataset_name,
        "capabilities": state.capabilities,
        "filter_options": get_filter_options(state.clean_df),
        "quality_report": state.quality_report,
    }


@router.get("/dataset/quality")
def dataset_quality() -> dict[str, Any]:
    """Return full data quality and validation report for the active dataset."""
    state = get_data_repository().get_state()
    return state.quality_report


@router.get("/analytics/executive")
def executive_overview(
    start_date: str | None = None,
    end_date: str | None = None,
    categories: str | None = None,
    regions: str | None = None,
    segments: str | None = None,
) -> dict[str, Any]:
    """Executive Overview dashboard data."""
    _, filtered, filter_summary = _get_filtered_df(start_date, end_date, categories, regions, segments)
    data = compute_executive_overview(filtered)
    data["filter_summary"] = filter_summary
    return data


@router.get("/analytics/sales")
def sales_intelligence(
    granularity: str = Query(default="M", pattern="^(D|W|M|Q|d|w|m|q)$"),
    start_date: str | None = None,
    end_date: str | None = None,
    categories: str | None = None,
    regions: str | None = None,
    segments: str | None = None,
) -> dict[str, Any]:
    """Sales Intelligence multi-granularity trends and breakdown."""
    _, filtered, filter_summary = _get_filtered_df(start_date, end_date, categories, regions, segments)
    data = compute_sales_intelligence(filtered, granularity=granularity)
    data["filter_summary"] = filter_summary
    return data


@router.get("/analytics/customers")
def customer_intelligence(
    start_date: str | None = None,
    end_date: str | None = None,
    categories: str | None = None,
    regions: str | None = None,
    segments: str | None = None,
) -> dict[str, Any]:
    """Customer Intelligence (RFM, Pareto, Cohorts)."""
    _, filtered, filter_summary = _get_filtered_df(start_date, end_date, categories, regions, segments)
    data = compute_customer_intelligence(filtered)
    data["filter_summary"] = filter_summary
    return data


@router.get("/analytics/products")
def product_intelligence(
    start_date: str | None = None,
    end_date: str | None = None,
    categories: str | None = None,
    regions: str | None = None,
    segments: str | None = None,
) -> dict[str, Any]:
    """Product Intelligence & Market-Basket Analysis."""
    _, filtered, filter_summary = _get_filtered_df(start_date, end_date, categories, regions, segments)
    data = compute_product_intelligence(filtered)
    data["filter_summary"] = filter_summary
    return data


@router.get("/analytics/pricing")
def pricing_intelligence(
    start_date: str | None = None,
    end_date: str | None = None,
    categories: str | None = None,
    regions: str | None = None,
    segments: str | None = None,
) -> dict[str, Any]:
    """Pricing & Profitability Intelligence."""
    _, filtered, filter_summary = _get_filtered_df(start_date, end_date, categories, regions, segments)
    data = compute_pricing_intelligence(filtered)
    data["filter_summary"] = filter_summary
    return data


@router.post("/analytics/pricing/simulate")
def pricing_simulate(req: PricingSimulationRequest) -> dict[str, Any]:
    """What-if discount scenario simulation."""
    state = get_data_repository().get_state()
    return simulate_pricing_scenario(
        state.clean_df,
        target_discount_pct=req.target_discount_pct,
        assumed_volume_change_pct=req.assumed_volume_change_pct,
        category=req.category,
        region=req.region,
    )


@router.get("/analytics/statistics")
def statistical_lab(
    start_date: str | None = None,
    end_date: str | None = None,
    categories: str | None = None,
    regions: str | None = None,
    segments: str | None = None,
) -> dict[str, Any]:
    """Statistical Analytics Laboratory."""
    _, filtered, filter_summary = _get_filtered_df(start_date, end_date, categories, regions, segments)
    data = compute_statistical_lab(filtered)
    data["filter_summary"] = filter_summary
    return data


@router.post("/forecasting/run")
def forecasting_run(req: ForecastRequest) -> dict[str, Any]:
    """Run chronological sales forecasting and backtesting."""
    state = get_data_repository().get_state()
    return run_sales_forecast(
        state.clean_df,
        horizon_months=req.horizon_months,
        test_months=req.test_months,
        category=req.category,
        region=req.region,
    )


@router.get("/ml/loss-risk/summary")
def ml_loss_risk_summary() -> dict[str, Any]:
    """Train/retrieve chronological Order Loss-Risk ML evaluation & explainability."""
    state = get_data_repository().get_state()
    svc = get_loss_risk_service()
    dataset_key = f"{state.dataset_id}:{len(state.clean_df)}"
    return svc.train_and_evaluate(
        state.clean_df,
        dataset_key=dataset_key,
        is_synthetic=(state.dataset_type == "synthetic_demo"),
    )


@router.post("/ml/loss-risk/predict")
def ml_loss_risk_predict(req: LossRiskPredictRequest) -> dict[str, Any]:
    """Predict loss probability for a single candidate order."""
    state = get_data_repository().get_state()
    svc = get_loss_risk_service()
    dataset_key = f"{state.dataset_id}:{len(state.clean_df)}"
    return svc.predict_single_order(
        state.clean_df,
        dataset_key=dataset_key,
        is_synthetic=(state.dataset_type == "synthetic_demo"),
        payload=req.model_dump(),
    )


@router.get("/sql/schema")
def sql_schema() -> dict[str, Any]:
    """Return DuckDB table schema and 10-row preview."""
    state = get_data_repository().get_state()
    return get_schema_preview(state.clean_df)


@router.get("/sql/examples")
def sql_examples() -> dict[str, Any]:
    """Return 20+ saved analytical SQL queries."""
    return {"queries": SAVED_SQL_QUERIES}


@router.post("/sql/execute")
def sql_execute(req: SQLQueryRequest) -> dict[str, Any]:
    """Execute a validated read-only SQL query against DuckDB."""
    state = get_data_repository().get_state()
    try:
        return execute_readonly_query(state.clean_df, query=req.query, limit=req.limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"SQL execution error: {exc}") from exc


@router.post("/ai/ask")
def ai_ask(req: AIAnalystRequest) -> dict[str, Any]:
    """Ask the AI Business Analyst (Gemini optional, deterministic fallback always available)."""
    state = get_data_repository().get_state()
    f = req.filters
    filtered = apply_filters(
        state.clean_df,
        start_date=f.start_date,
        end_date=f.end_date,
        categories=f.categories,
        regions=f.regions,
        segments=f.segments,
    )
    filter_summary = {**f.model_dump(), "filtered_rows": int(len(filtered))}
    return answer_business_question(
        filtered,
        question=req.question,
        filter_summary=filter_summary,
        is_synthetic=(state.dataset_type == "synthetic_demo"),
    )


@router.get("/reports/export")
def export_report(
    format: str = Query(default="csv", pattern="^(csv|excel|pdf)$"),
    start_date: str | None = None,
    end_date: str | None = None,
    categories: str | None = None,
    regions: str | None = None,
    segments: str | None = None,
) -> Response:
    """Download filtered analytical report in CSV, Excel, or PDF format."""
    state, filtered, filter_summary = _get_filtered_df(start_date, end_date, categories, regions, segments)
    if format == "csv":
        data = export_filtered_csv(filtered)
        return Response(
            content=data,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="retailiq_filtered_data.csv"'},
        )
    if format == "excel":
        data = export_excel_workbook(filtered, state.dataset_name, filter_summary)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="retailiq_analytics_workbook.xlsx"'},
        )
    data = export_pdf_report(
        filtered,
        dataset_name=state.dataset_name,
        is_synthetic=(state.dataset_type == "synthetic_demo"),
        filter_summary=filter_summary,
    )
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="retailiq_executive_report.pdf"'},
    )
