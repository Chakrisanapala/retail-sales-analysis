"""FastAPI application entrypoint for RetailIQ."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.api.routes import router as api_router
from backend.app.core.config import PROJECT_ROOT, get_settings
from backend.app.core.logging_config import configure_logging
from backend.app.services.data_service import get_data_repository

settings = get_settings()
logger = configure_logging(settings.retailiq_log_level)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Warm up default dataset on startup."""
    state = get_data_repository().get_state()
    logger.info("Loaded dataset '%s' (%s rows, type=%s)", state.dataset_name, len(state.clean_df), state.dataset_type)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="RetailIQ — Intelligent Retail Analytics & Business Decision Platform API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


# Serve built React frontend if frontend/dist exists
frontend_dist = PROJECT_ROOT / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
