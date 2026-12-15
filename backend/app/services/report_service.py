"""Downloadable Business Report Centre (CSV, Excel, and PDF)."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.analytics.customer import compute_customer_intelligence
from backend.app.analytics.executive import compute_executive_overview
from backend.app.analytics.pricing import compute_pricing_intelligence


def export_filtered_csv(df: pd.DataFrame) -> bytes:
    """Export filtered transaction dataset as UTF-8 CSV."""
    export_df = df.copy()
    for col in export_df.select_dtypes(include=["datetime64[ns]", "datetimetz"]).columns:
        export_df[col] = export_df[col].dt.strftime("%Y-%m-%d")
    return export_df.to_csv(index=False).encode("utf-8")


def export_excel_workbook(
    df: pd.DataFrame, dataset_name: str, filter_summary: dict[str, Any]
) -> bytes:
    """Build a multi-sheet Excel analytical workbook."""
    exec_data = compute_executive_overview(df)
    pricing_data = compute_pricing_intelligence(df)
    cust_data = compute_customer_intelligence(df)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        # Sheet 1: Executive KPIs
        kpi_rows = [{"Metric": k, "Value": v} for k, v in exec_data["kpis"].items()]
        kpi_rows.append({"Metric": "Dataset", "Value": dataset_name})
        kpi_rows.append({"Metric": "Active_Filters", "Value": str(filter_summary)})
        pd.DataFrame(kpi_rows).to_excel(writer, sheet_name="Executive_KPIs", index=False)

        # Sheet 2: Category & Region
        if exec_data["category_performance"]:
            pd.DataFrame(exec_data["category_performance"]).to_excel(
                writer, sheet_name="Category_Performance", index=False
            )
        if exec_data["regional_performance"]:
            pd.DataFrame(exec_data["regional_performance"]).to_excel(
                writer, sheet_name="Regional_Performance", index=False
            )

        # Sheet 3: Products
        if exec_data["top_products"]:
            pd.DataFrame(exec_data["top_products"]).to_excel(
                writer, sheet_name="Top_Products", index=False
            )
        if exec_data["loss_making_products"]:
            pd.DataFrame(exec_data["loss_making_products"]).to_excel(
                writer, sheet_name="Loss_Making_Products", index=False
            )

        # Sheet 4: Discount Bands
        if pricing_data.get("available"):
            pd.DataFrame(pricing_data["discount_bands"]).to_excel(
                writer, sheet_name="Discount_Bands", index=False
            )

        # Sheet 5: RFM Segments
        if cust_data.get("available"):
            pd.DataFrame(cust_data["segments"]).to_excel(
                writer, sheet_name="RFM_Segments", index=False
            )

    buf.seek(0)
    return buf.read()


def export_pdf_report(
    df: pd.DataFrame, dataset_name: str, is_synthetic: bool, filter_summary: dict[str, Any]
) -> bytes:
    """Generate a clean executive PDF report using ReportLab."""
    exec_data = compute_executive_overview(df)
    kpis = exec_data["kpis"]

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    story: list[Any] = []

    story.append(Paragraph("RetailIQ — Executive Business Intelligence Report", styles["Title"]))
    story.append(
        Paragraph(
            f"Dataset: <b>{dataset_name}</b> ({'Synthetic Demo' if is_synthetic else 'Real Benchmark / Uploaded'}) | "
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            styles["Normal"],
        )
    )
    story.append(Paragraph(f"Active Filters: {filter_summary}", styles["Normal"]))
    story.append(Spacer(1, 14))

    # KPI Table
    story.append(Paragraph("1. Key Performance Indicators", styles["Heading2"]))
    kpi_table_data = [
        ["Metric", "Value"],
        ["Total Revenue", f"${kpis['total_revenue']:,.2f}"],
        ["Total Profit", f"${kpis['total_profit']:,.2f}" if kpis["total_profit"] is not None else "N/A"],
        [
            "Weighted Profit Margin",
            f"{kpis['weighted_profit_margin']}%" if kpis["weighted_profit_margin"] is not None else "N/A",
        ],
        ["Unique Orders", f"{kpis['total_orders']:,}"],
        ["Transaction Line Items", f"{kpis['line_items']:,}"],
        ["Average Order Value (AOV)", f"${kpis['average_order_value']:,.2f}"],
        ["Unique Customers", f"{kpis['unique_customers']:,}"],
        ["Units Sold", f"{kpis['units_sold']:,}"],
    ]
    t = Table(kpi_table_data, colWidths=[240, 240])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 14))

    # Category Table
    if exec_data["category_performance"]:
        story.append(Paragraph("2. Category Performance", styles["Heading2"]))
        cat_rows = [["Category", "Revenue", "Share %", "Profit", "Weighted Margin %"]]
        for c in exec_data["category_performance"]:
            cat_rows.append(
                [
                    c["category"],
                    f"${c['revenue']:,.2f}",
                    f"{c['revenue_share_pct']}%",
                    f"${c['profit']:,.2f}" if c["profit"] is not None else "N/A",
                    f"{c['weighted_margin_pct']}%" if c["weighted_margin_pct"] is not None else "N/A",
                ]
            )
        ct = Table(cat_rows, colWidths=[110, 100, 70, 100, 100])
        ct.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(ct)
        story.append(Spacer(1, 14))

    # Evidence-Based Insights
    story.append(Paragraph("3. Key Evidence-Based Insights & Limitations", styles["Heading2"]))
    for ins in exec_data["insights"]:
        story.append(Paragraph(f"• {ins}", styles["Normal"]))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "• Limitation: Metrics reflect historical transaction records and descriptive associations, not causal experiments.",
            styles["Normal"],
        )
    )

    doc.build(story)
    buf.seek(0)
    return buf.read()
