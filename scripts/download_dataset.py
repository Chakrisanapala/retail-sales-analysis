"""Download and verify the public Sample Superstore dataset for RetailIQ."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
TARGET_FILE = RAW_DIR / "sample_superstore.csv"
METADATA_FILE = RAW_DIR / "dataset_metadata.json"

CANDIDATE_URLS = [
    "https://raw.githubusercontent.com/eyowhite/Data-Analysis/main/Sample%20-%20Superstore.csv",
    "https://raw.githubusercontent.com/Abhya-Jain/E-Commerce-Sales-Analysis/main/Sample%20-%20Superstore.csv",
]


def download_superstore(force: bool = False) -> Path:
    """Download Sample - Superstore.csv into data/raw/ and write attribution metadata."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if TARGET_FILE.exists() and not force:
        print(f"[OK] Dataset already exists at {TARGET_FILE}")
        return TARGET_FILE

    last_error: Exception | None = None
    for url in CANDIDATE_URLS:
        try:
            print(f"[INFO] Downloading Sample Superstore from {url} ...")
            req = Request(url, headers={"User-Agent": "RetailIQ-Dataset-Fetcher/2.0"})
            with urlopen(req, timeout=30) as resp:
                raw_bytes = resp.read()
            TARGET_FILE.write_bytes(raw_bytes)

            # Validate readability with pandas (Superstore CSV often uses latin1/cp1252 or utf-8)
            df = None
            for enc in ("utf-8", "latin1", "cp1252"):
                try:
                    df = pd.read_csv(TARGET_FILE, encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
            if df is None or df.empty:
                raise ValueError("Downloaded CSV could not be decoded or is empty.")

            metadata = {
                "dataset_name": "Sample - Superstore",
                "dataset_type": "real_benchmark",
                "source_url": url,
                "origin": "Tableau (Salesforce) Sample Superstore training dataset",
                "license": "Sample training data provided by Tableau for educational/demonstration use; raw CSV excluded from Git.",
                "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                "row_count": int(len(df)),
                "columns": list(df.columns),
                "currency": "USD ($)",
                "limitations": [
                    "Standard Tableau benchmark retail dataset for analytics education; not live proprietary enterprise data.",
                    "Contains line-item order records; lacks product unit cost, inventory levels, and customer demographics.",
                    "Negative Profit values represent unprofitable discounted/high-cost line items rather than explicit return flags.",
                ],
            }
            METADATA_FILE.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
            print(f"[OK] Saved {len(df):,} rows to {TARGET_FILE}")
            return TARGET_FILE
        except Exception as exc:
            last_error = exc
            print(f"[WARN] Failed from {url}: {exc}")

    raise RuntimeError(f"Could not download Sample Superstore dataset: {last_error}")


if __name__ == "__main__":
    force_flag = "--force" in sys.argv
    download_superstore(force=force_flag)
