"""Dataset ingestion, schema validation, quality reporting, and filtering service."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from backend.app.core.config import RAW_DATA_DIR, UPLOADS_DIR, get_settings

logger = logging.getLogger("retailiq.data_service")

# Canonical column aliases for automatic mapping of common retail CSV/Excel files
COLUMN_ALIASES: dict[str, list[str]] = {
    "Order_ID": ["Order ID", "Order_ID", "InvoiceNo", "Invoice No", "order_id", "Transaction ID"],
    "Order_Date": ["Order Date", "Order_Date", "InvoiceDate", "Date", "order_date", "Transaction Date"],
    "Ship_Date": ["Ship Date", "Ship_Date", "ship_date"],
    "Ship_Mode": ["Ship Mode", "Ship_Mode", "Shipping Mode", "ship_mode"],
    "Customer_ID": ["Customer ID", "Customer_ID", "CustomerID", "customer_id"],
    "Customer_Name": ["Customer Name", "Customer_Name", "customer_name"],
    "Segment": ["Segment", "Customer Segment", "segment"],
    "Country": ["Country", "country"],
    "City": ["City", "city"],
    "State": ["State", "state", "Province"],
    "Region": ["Region", "region", "Territory"],
    "Product_ID": ["Product ID", "Product_ID", "StockCode", "SKU", "product_id"],
    "Category": ["Category", "Product Category", "category"],
    "Sub_Category": ["Sub-Category", "Sub_Category", "SubCategory", "sub_category"],
    "Product_Name": ["Product Name", "Product_Name", "Description", "product_name"],
    "Sales": ["Sales", "Revenue", "Total", "Amount", "sales", "revenue"],
    "Quantity": ["Quantity", "Qty", "quantity", "Units"],
    "Discount": ["Discount", "Discount Rate", "discount"],
    "Profit": ["Profit", "Net Profit", "profit"],
}

REQUIRED_CORE_COLUMNS = ["Order_Date", "Sales"]


@dataclass
class DatasetState:
    """Holds the active dataset, metadata, and data quality report."""

    dataset_id: str
    dataset_name: str
    dataset_type: str  # "real_benchmark" | "uploaded_real" | "synthetic_demo"
    currency_symbol: str
    raw_df: pd.DataFrame
    clean_df: pd.DataFrame
    quality_report: dict[str, Any]
    capabilities: dict[str, bool]
    metadata: dict[str, Any] = field(default_factory=dict)


def _standardize_columns(
    df: pd.DataFrame, custom_mapping: dict[str, str] | None = None
) -> tuple[pd.DataFrame, dict[str, str]]:
    """Map raw column names to RetailIQ canonical schema."""
    rename_map: dict[str, str] = {}
    if custom_mapping:
        for raw_col, canonical in custom_mapping.items():
            if raw_col in df.columns and canonical:
                rename_map[raw_col] = canonical

    existing_targets = set(rename_map.values())
    lower_lookup = {c.strip().lower(): c for c in df.columns}

    for canonical, aliases in COLUMN_ALIASES.items():
        if canonical in existing_targets:
            continue
        for alias in aliases:
            if alias in df.columns and alias not in rename_map:
                rename_map[alias] = canonical
                existing_targets.add(canonical)
                break
            alias_lower = alias.strip().lower()
            if alias_lower in lower_lookup:
                actual = lower_lookup[alias_lower]
                if actual not in rename_map:
                    rename_map[actual] = canonical
                    existing_targets.add(canonical)
                    break

    standardized = df.rename(columns=rename_map).copy()
    return standardized, rename_map


def _detect_capabilities(df: pd.DataFrame) -> dict[str, bool]:
    """Determine which analytical modules are supported by the active dataset."""
    has_date = "Order_Date" in df.columns and df["Order_Date"].notna().sum() >= 10
    has_sales = "Sales" in df.columns and df["Sales"].notna().sum() >= 10
    has_profit = "Profit" in df.columns and df["Profit"].notna().sum() >= 10
    has_discount = "Discount" in df.columns and df["Discount"].notna().sum() >= 10
    has_customer = "Customer_ID" in df.columns and df["Customer_ID"].nunique() >= 5
    has_order = "Order_ID" in df.columns and df["Order_ID"].nunique() >= 5
    has_product = "Product_Name" in df.columns or "Sub_Category" in df.columns
    has_category = "Category" in df.columns and df["Category"].nunique() >= 1
    has_region = "Region" in df.columns and df["Region"].nunique() >= 1
    has_segment = "Segment" in df.columns and df["Segment"].nunique() >= 1
    has_quantity = "Quantity" in df.columns and df["Quantity"].notna().any()

    months_count = 0
    if has_date:
        months_count = int(df["Order_Date"].dt.to_period("M").nunique())

    return {
        "executive_overview": bool(has_date and has_sales),
        "sales_intelligence": bool(has_date and has_sales),
        "customer_intelligence": bool(has_date and has_sales and has_customer),
        "product_intelligence": bool(has_sales and has_product),
        "market_basket": bool(has_order and has_product),
        "pricing_profitability": bool(has_sales and has_profit and has_discount),
        "statistical_lab": bool(has_sales and (has_profit or has_category)),
        "forecasting": bool(has_date and has_sales and months_count >= 12),
        "loss_risk_ml": bool(has_profit and has_sales and has_discount and has_category and len(df) >= 100),
        "sql_workspace": bool(not df.empty),
        "quantity_metrics": bool(has_quantity),
        "regional_analysis": bool(has_region),
        "segment_analysis": bool(has_segment),
    }


def _build_quality_report(
    raw_df: pd.DataFrame,
    clean_df: pd.DataFrame,
    dataset_name: str,
    dataset_type: str,
    source_info: str,
    column_mapping: dict[str, str],
    invalid_dates_count: int,
    invalid_numeric_count: int,
    capabilities: dict[str, bool],
) -> dict[str, Any]:
    """Generate a comprehensive, transparent data quality report."""
    missing_by_col = {
        str(col): int(cnt) for col, cnt in raw_df.isna().sum().items() if int(cnt) > 0
    }
    completeness = {
        str(col): round(float((1.0 - clean_df[col].isna().mean()) * 100.0), 2)
        for col in clean_df.columns
    }
    dtypes = {str(col): str(dtype) for col, dtype in clean_df.dtypes.items()}
    duplicate_rows = int(raw_df.duplicated().sum())

    negative_sales_count = int((clean_df["Sales"] < 0).sum()) if "Sales" in clean_df.columns else 0
    negative_profit_count = int((clean_df["Profit"] < 0).sum()) if "Profit" in clean_df.columns else 0

    outliers: dict[str, Any] = {}
    for col in ("Sales", "Profit"):
        if col in clean_df.columns and clean_df[col].notna().sum() > 10:
            q1 = float(clean_df[col].quantile(0.25))
            q3 = float(clean_df[col].quantile(0.75))
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            cnt = int(((clean_df[col] < lower) | (clean_df[col] > upper)).sum())
            outliers[col] = {
                "iqr_lower": round(lower, 2),
                "iqr_upper": round(upper, 2),
                "outlier_count": cnt,
                "outlier_pct": round(cnt / len(clean_df) * 100.0, 2) if len(clean_df) else 0.0,
            }

    date_min = (
        clean_df["Order_Date"].min().strftime("%Y-%m-%d")
        if "Order_Date" in clean_df.columns and clean_df["Order_Date"].notna().any()
        else None
    )
    date_max = (
        clean_df["Order_Date"].max().strftime("%Y-%m-%d")
        if "Order_Date" in clean_df.columns and clean_df["Order_Date"].notna().any()
        else None
    )

    cleaning_operations = [
        "Standardized column names to RetailIQ canonical schema.",
        f"Parsed Order_Date to datetime ({invalid_dates_count} unparseable date rows excluded).",
        f"Coerced numeric fields Sales/Profit/Quantity/Discount ({invalid_numeric_count} invalid numeric Sales rows excluded).",
        "Preserved negative Sales/Profit records (returns/losses) rather than silently deleting them.",
        "Derived Year, Quarter, Month, and Transaction_Margin_Pct helper columns.",
    ]

    unsupported = [k for k, v in capabilities.items() if not v]

    return {
        "dataset_name": dataset_name,
        "dataset_type": dataset_type,
        "is_synthetic": dataset_type == "synthetic_demo",
        "source": source_info,
        "raw_records": int(len(raw_df)),
        "clean_records": int(len(clean_df)),
        "date_coverage": {"min_date": date_min, "max_date": date_max},
        "duplicate_rows": duplicate_rows,
        "invalid_dates_dropped": invalid_dates_count,
        "invalid_numeric_dropped": invalid_numeric_count,
        "negative_sales_records": negative_sales_count,
        "negative_profit_records": negative_profit_count,
        "missing_values": missing_by_col,
        "column_completeness_pct": completeness,
        "detected_dtypes": dtypes,
        "outliers_iqr": outliers,
        "column_mapping_applied": column_mapping,
        "cleaning_operations": cleaning_operations,
        "capabilities": capabilities,
        "unsupported_capabilities": unsupported,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def _clean_and_validate(
    raw_df: pd.DataFrame,
    dataset_id: str,
    dataset_name: str,
    dataset_type: str,
    source_info: str,
    currency_symbol: str = "$",
    custom_mapping: dict[str, str] | None = None,
    metadata: dict[str, Any] | None = None,
) -> DatasetState:
    """Validate, clean, and enrich a raw retail DataFrame without mutating raw_df."""
    df, mapping = _standardize_columns(raw_df, custom_mapping=custom_mapping)

    missing_required = [c for c in REQUIRED_CORE_COLUMNS if c not in df.columns]
    if missing_required:
        raise ValueError(
            f"Dataset is missing required columns after mapping: {missing_required}. "
            f"Available columns: {list(raw_df.columns)}"
        )

    # Parse dates
    df["Order_Date"] = pd.to_datetime(df["Order_Date"], errors="coerce")
    invalid_dates = int(df["Order_Date"].isna().sum())
    df = df.dropna(subset=["Order_Date"]).copy()

    if "Ship_Date" in df.columns:
        df["Ship_Date"] = pd.to_datetime(df["Ship_Date"], errors="coerce")

    # Coerce numeric columns
    df["Sales"] = pd.to_numeric(df["Sales"], errors="coerce")
    invalid_sales = int(df["Sales"].isna().sum())
    df = df.dropna(subset=["Sales"]).copy()

    for num_col in ("Profit", "Quantity", "Discount"):
        if num_col in df.columns:
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    if "Discount" in df.columns:
        # Normalize percentage discounts (e.g. 20 -> 0.20) if values > 1
        if df["Discount"].dropna().max() > 1.0:
            df["Discount"] = df["Discount"] / 100.0
        df["Discount"] = df["Discount"].fillna(0.0).clip(0.0, 1.0)

    if "Quantity" in df.columns:
        df["Quantity"] = df["Quantity"].fillna(1).astype(int)

    # Clean string dimensions
    for str_col in (
        "Order_ID",
        "Customer_ID",
        "Customer_Name",
        "Segment",
        "Region",
        "Category",
        "Sub_Category",
        "Product_ID",
        "Product_Name",
        "Ship_Mode",
        "State",
        "City",
    ):
        if str_col in df.columns:
            df[str_col] = df[str_col].astype(str).str.strip()

    # Derived time and helper columns
    df["Year"] = df["Order_Date"].dt.year
    df["Month"] = df["Order_Date"].dt.to_period("M").astype(str)
    df["Quarter"] = df["Order_Date"].dt.to_period("Q").astype(str)
    df["DayOfWeek"] = df["Order_Date"].dt.day_name()

    if "Profit" in df.columns:
        df["Is_Loss"] = df["Profit"] < 0
        df["Transaction_Margin_Pct"] = np.where(
            df["Sales"] != 0, (df["Profit"] / df["Sales"] * 100.0).round(2), np.nan
        )

    capabilities = _detect_capabilities(df)
    quality_report = _build_quality_report(
        raw_df=raw_df,
        clean_df=df,
        dataset_name=dataset_name,
        dataset_type=dataset_type,
        source_info=source_info,
        column_mapping=mapping,
        invalid_dates_count=invalid_dates,
        invalid_numeric_count=invalid_sales,
        capabilities=capabilities,
    )

    return DatasetState(
        dataset_id=dataset_id,
        dataset_name=dataset_name,
        dataset_type=dataset_type,
        currency_symbol=currency_symbol,
        raw_df=raw_df,
        clean_df=df.sort_values("Order_Date").reset_index(drop=True),
        quality_report=quality_report,
        capabilities=capabilities,
        metadata=metadata or {},
    )


def generate_synthetic_demo_df(n: int = 5000, seed: int = 42) -> pd.DataFrame:
    """Generate a clearly labeled synthetic retail demo dataset with realistic seasonality and stochastic profit."""
    rng = np.random.default_rng(seed)

    categories = ["Technology", "Furniture", "Office Supplies"]
    sub_cats = {
        "Technology": ["Phones", "Machines", "Accessories", "Copiers"],
        "Furniture": ["Chairs", "Tables", "Bookcases", "Furnishings"],
        "Office Supplies": ["Binders", "Paper", "Storage", "Appliances"],
    }
    product_prefixes = {
        "Phones": ["SmartPhone Pro", "VoIP Desk Phone", "Wireless Headset"],
        "Machines": ["Laser Printer X", "3D Scanner", "Thermal Labeler"],
        "Accessories": ["USB-C Dock", "Ergonomic Mouse", "Mechanical Keyboard"],
        "Copiers": ["Office Copier 400", "Duplex Copier Pro"],
        "Chairs": ["Ergo Mesh Chair", "Executive Leather Chair", "Task Swivel Chair"],
        "Tables": ["Conference Table", "Standing Desk", "Folding Worktable"],
        "Bookcases": ["5-Shelf Bookcase", "Oak Storage Rack"],
        "Furnishings": ["LED Desk Lamp", "Acoustic Panel", "Monitor Riser"],
        "Binders": ["Heavy-Duty Binder", "Ring Binder Pack"],
        "Paper": ["Premium Copy Paper", "Recycled A4 Ream"],
        "Storage": ["Modular File Box", "Steel Filing Cabinet"],
        "Appliances": ["Office Coffee Maker", "Air Purifier Mini", "Paper Shredder"],
    }
    segments = ["Consumer", "Corporate", "Home Office"]
    regions = ["West", "East", "Central", "South"]
    ship_modes = ["Standard Class", "Second Class", "First Class", "Same Day"]

    # Generate dates with Q4 seasonality weights (Nov/Dec higher)
    all_days = pd.date_range("2021-01-01", "2024-12-31", freq="D")
    month_weights = np.array(
        [0.75, 0.70, 0.90, 0.88, 0.92, 0.98, 0.95, 1.00, 1.15, 1.10, 1.45, 1.55]
    )
    day_probs = month_weights[all_days.month - 1]
    day_probs = day_probs / day_probs.sum()
    order_dates = rng.choice(all_days, size=n, p=day_probs)

    cat_choice = rng.choice(categories, size=n, p=[0.34, 0.28, 0.38])
    sub_choice = [str(rng.choice(sub_cats[c])) for c in cat_choice]
    prod_choice = [f"{rng.choice(product_prefixes[sc])} #{rng.integers(10, 99)}" for sc in sub_choice]

    base_sales = {"Technology": 420.0, "Furniture": 340.0, "Office Supplies": 95.0}
    base_margin = {"Technology": 0.19, "Furniture": 0.11, "Office Supplies": 0.23}

    sales_vals = np.array(
        [max(12.0, float(rng.lognormal(np.log(base_sales[c]), 0.68))) for c in cat_choice]
    )
    discount = rng.choice([0.0, 0.10, 0.20, 0.30, 0.40, 0.50], size=n, p=[0.46, 0.20, 0.15, 0.10, 0.06, 0.03])

    # Stochastic profit with realistic noise so ML is non-trivial and not 100% deterministic
    noise = rng.normal(0.0, 0.08, size=n)
    margin_ratio = np.array([base_margin[c] for c in cat_choice]) - discount * 0.95 + noise
    profit_vals = sales_vals * margin_ratio

    order_ids = [f"SYN-{pd.Timestamp(d).year}-{rng.integers(10000, 99999)}" for d in order_dates]
    cust_ids = [f"CUST-{rng.integers(1000, 2200):04d}" for _ in range(n)]

    return pd.DataFrame(
        {
            "Order ID": order_ids,
            "Order Date": pd.to_datetime(order_dates),
            "Ship Mode": rng.choice(ship_modes, size=n, p=[0.60, 0.20, 0.15, 0.05]),
            "Customer ID": cust_ids,
            "Segment": rng.choice(segments, size=n, p=[0.51, 0.30, 0.19]),
            "Region": rng.choice(regions, size=n, p=[0.32, 0.29, 0.23, 0.16]),
            "Category": cat_choice,
            "Sub-Category": sub_choice,
            "Product Name": prod_choice,
            "Sales": np.round(sales_vals, 2),
            "Quantity": rng.integers(1, 11, size=n),
            "Discount": discount,
            "Profit": np.round(profit_vals, 2),
        }
    )


def _read_tabular_file(file_path: Path) -> pd.DataFrame:
    """Read CSV or Excel file safely with encoding fallback."""
    suffix = file_path.suffix.lower()
    if suffix in (".xlsx", ".xls"):
        return pd.read_excel(file_path)
    for enc in ("utf-8", "latin1", "cp1252"):
        try:
            return pd.read_csv(file_path, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Unable to decode {file_path.name} with UTF-8, Latin-1, or CP1252.")


class DataRepository:
    """In-memory manager for active dataset state."""

    def __init__(self) -> None:
        self._state: DatasetState | None = None
        self._uploaded_path: Path | None = None

    def get_state(self) -> DatasetState:
        """Return current dataset state, loading default real Superstore if available."""
        if self._state is None:
            superstore_path = RAW_DATA_DIR / "sample_superstore.csv"
            if superstore_path.exists():
                self.load_dataset("superstore_real")
            else:
                self.load_dataset("synthetic_demo")
        assert self._state is not None
        return self._state

    def load_dataset(self, dataset_id: str) -> DatasetState:
        """Load one of the supported datasets: superstore_real, synthetic_demo, or uploaded."""
        if dataset_id == "superstore_real":
            csv_path = RAW_DATA_DIR / "sample_superstore.csv"
            if not csv_path.exists():
                raise FileNotFoundError(
                    "Sample Superstore CSV not found in data/raw/sample_superstore.csv. "
                    "Run scripts/download_dataset.py first."
                )
            raw_df = _read_tabular_file(csv_path)
            meta_path = RAW_DATA_DIR / "dataset_metadata.json"
            meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
            self._state = _clean_and_validate(
                raw_df=raw_df,
                dataset_id="superstore_real",
                dataset_name="Sample Superstore (Public Benchmark)",
                dataset_type="real_benchmark",
                source_info=meta.get("source_url", "data/raw/sample_superstore.csv"),
                currency_symbol="$",
                metadata=meta,
            )
            return self._state

        if dataset_id == "synthetic_demo":
            settings = get_settings()
            raw_df = generate_synthetic_demo_df(n=5000, seed=settings.random_seed)
            self._state = _clean_and_validate(
                raw_df=raw_df,
                dataset_id="synthetic_demo",
                dataset_name="Synthetic Retail Demo (5,000 rows)",
                dataset_type="synthetic_demo",
                source_info="Deterministic numpy generator (seed=42) for demo/testing",
                currency_symbol="$",
                metadata={
                    "dataset_type": "synthetic_demo",
                    "license": "Generated locally for demonstration",
                    "limitations": [
                        "Synthetic demo dataset; not real commercial transaction history."
                    ],
                },
            )
            return self._state

        if dataset_id == "uploaded" and self._uploaded_path and self._uploaded_path.exists():
            return self.load_uploaded_file(self._uploaded_path)

        raise ValueError(f"Unknown or unavailable dataset_id: {dataset_id}")

    def load_uploaded_file(
        self, file_path: Path, custom_mapping: dict[str, str] | None = None
    ) -> DatasetState:
        """Load a user-uploaded CSV or Excel file."""
        raw_df = _read_tabular_file(file_path)
        self._uploaded_path = file_path
        self._state = _clean_and_validate(
            raw_df=raw_df,
            dataset_id="uploaded",
            dataset_name=f"Uploaded: {file_path.name}",
            dataset_type="uploaded_real",
            source_info=f"User upload ({file_path.name})",
            currency_symbol="$",
            custom_mapping=custom_mapping,
        )
        return self._state


_REPO = DataRepository()


def get_data_repository() -> DataRepository:
    """Return singleton DataRepository instance."""
    return _REPO


def apply_filters(
    df: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
    categories: list[str] | None = None,
    regions: list[str] | None = None,
    segments: list[str] | None = None,
) -> pd.DataFrame:
    """Apply global date and dimension filters safely without mutating the source DataFrame."""
    if df.empty:
        return df.copy()

    mask = pd.Series(True, index=df.index)
    if start_date and "Order_Date" in df.columns:
        mask &= df["Order_Date"] >= pd.to_datetime(start_date)
    if end_date and "Order_Date" in df.columns:
        mask &= df["Order_Date"] <= pd.to_datetime(end_date)
    if categories and "Category" in df.columns:
        mask &= df["Category"].isin(categories)
    if regions and "Region" in df.columns:
        mask &= df["Region"].isin(regions)
    if segments and "Segment" in df.columns:
        mask &= df["Segment"].isin(segments)

    return df.loc[mask].copy()


def get_filter_options(df: pd.DataFrame) -> dict[str, Any]:
    """Return available filter values and date bounds for the active dataset."""
    return {
        "min_date": df["Order_Date"].min().strftime("%Y-%m-%d") if not df.empty else None,
        "max_date": df["Order_Date"].max().strftime("%Y-%m-%d") if not df.empty else None,
        "categories": sorted(df["Category"].dropna().unique().tolist()) if "Category" in df.columns else [],
        "regions": sorted(df["Region"].dropna().unique().tolist()) if "Region" in df.columns else [],
        "segments": sorted(df["Segment"].dropna().unique().tolist()) if "Segment" in df.columns else [],
    }
