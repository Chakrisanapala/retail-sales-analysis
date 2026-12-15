"""Application configuration for RetailIQ."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root: retail-sales-analysis/
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
OUTPUT_DIR = PROJECT_ROOT / "output"
UPLOADS_DIR = PROJECT_ROOT / "uploads"
DOCS_DIR = PROJECT_ROOT / "docs"


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RetailIQ – Intelligent Retail Analytics & Business Decision Platform"
    app_version: str = "2.0.0"

    retailiq_host: str = "127.0.0.1"
    retailiq_port: int = 8000
    retailiq_log_level: str = "INFO"
    retailiq_max_upload_mb: int = 25

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    default_currency_symbol: str = "$"
    random_seed: int = 42

    # SQL safety limits
    sql_max_rows: int = 1000
    sql_timeout_seconds: float = 5.0


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    for directory in (RAW_DATA_DIR, PROCESSED_DATA_DIR, OUTPUT_DIR, UPLOADS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    return Settings()


def get_gemini_api_key() -> str:
    """Read Gemini API key dynamically from environment or settings."""
    return os.environ.get("GEMINI_API_KEY", "") or get_settings().gemini_api_key
