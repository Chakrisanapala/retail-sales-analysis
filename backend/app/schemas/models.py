"""Pydantic request and response schemas for RetailIQ."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class FilterParams(BaseModel):
    """Global analytical filters."""

    start_date: str | None = None
    end_date: str | None = None
    categories: list[str] = Field(default_factory=list)
    regions: list[str] = Field(default_factory=list)
    segments: list[str] = Field(default_factory=list)


class DatasetSwitchRequest(BaseModel):
    """Request to switch active dataset."""

    dataset_id: str = Field(..., description="superstore_real | synthetic_demo | uploaded")


class SQLQueryRequest(BaseModel):
    """Request to execute a read-only SQL query against DuckDB."""

    query: str = Field(..., min_length=1, max_length=10000)
    limit: int = Field(default=500, ge=1, le=1000)


class PricingSimulationRequest(BaseModel):
    """What-if discount simulation request."""

    category: str | None = None
    region: str | None = None
    target_discount_pct: float = Field(..., ge=0.0, le=80.0)
    assumed_volume_change_pct: float = Field(default=0.0, ge=-50.0, le=100.0)


class ForecastRequest(BaseModel):
    """Time-series sales forecasting request."""

    horizon_months: int = Field(default=6, ge=1, le=18)
    test_months: int = Field(default=6, ge=2, le=12)
    category: str | None = None
    region: str | None = None


class LossRiskPredictRequest(BaseModel):
    """Single-order loss-risk inference request (pre-decision features only)."""

    category: str
    sub_category: str
    segment: str
    region: str
    ship_mode: str
    sales: float = Field(..., gt=0)
    quantity: int = Field(..., ge=1, le=1000)
    discount: float = Field(..., ge=0.0, le=0.9)
    order_month: int = Field(default=11, ge=1, le=12)


class AIAnalystRequest(BaseModel):
    """Question to the AI Business Analyst."""

    question: str = Field(..., min_length=2, max_length=1000)
    filters: FilterParams = Field(default_factory=FilterParams)


class GenericResponse(BaseModel):
    """Generic JSON response wrapper."""

    status: str = "ok"
    data: dict[str, Any]
