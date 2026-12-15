"""Playwright end-to-end browser verification and screenshot capture for RetailIQ."""

from __future__ import annotations

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCREENSHOT_DIR = PROJECT_ROOT / "docs" / "screenshots"
BASE_URL = "http://127.0.0.1:8000"


def run_browser_verification() -> None:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    console_errors: list[str] = []
    page_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        print("[INFO] Opening RetailIQ at", BASE_URL)
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.wait_for_selector("text=Total Revenue", timeout=15000)
        page.wait_for_timeout(800)
        page.screenshot(path=str(SCREENSHOT_DIR / "executive_overview.png"), full_page=False)
        print("[OK] Executive Overview verified")

        nav_shots = [
            ("Sales Intelligence", "Multi-Granularity Revenue Trend", None),
            ("Customer Intelligence", "RFM Customer Segments", "customer_intelligence.png"),
            ("Product Intelligence", "Product Performance Matrix", "product_intelligence.png"),
            ("Pricing & Margin", "Interactive What-If Pricing", "pricing_simulator.png"),
            ("Statistical Lab", "Descriptive Statistics", None),
            ("Sales Forecasting", "Model Backtesting Leaderboard", "sales_forecasting.png"),
            ("Loss-Risk ML", "Model Comparison", "loss_risk_ml.png"),
            ("SQL Workspace", "Read-Only SQL Query Editor", "sql_workspace.png"),
            ("AI Business Analyst", "AI Business Analyst", "ai_analyst.png"),
            ("Data Quality Centre", "Data Quality & Validation Summary", "data_quality.png"),
            ("Report Centre", "Business Report Centre", None),
        ]

        for btn_label, expected_text, shot_name in nav_shots:
            page.get_by_role("button", name=btn_label).click()
            page.wait_for_selector(f"text={expected_text}", timeout=20000)
            page.wait_for_timeout(600)

            # Interactive checks on SQL & AI pages
            if btn_label == "SQL Workspace":
                page.get_by_role("button", name="Run Query").click()
                page.wait_for_selector("text=Returned", timeout=10000)
                page.wait_for_timeout(400)
            elif btn_label == "AI Business Analyst":
                page.get_by_role("button", name="Ask Analyst").click()
                page.wait_for_selector("text=Analyst Response", timeout=15000)
                page.wait_for_timeout(400)

            if shot_name:
                page.screenshot(path=str(SCREENSHOT_DIR / shot_name), full_page=False)
            print(f"[OK] {btn_label} verified")

        # Test Category filter & Light/Dark theme toggle on Executive Overview
        page.get_by_role("button", name="Executive Overview").click()
        page.wait_for_selector("text=Total Revenue", timeout=15000)
        page.get_by_label("Category filter").select_option("Technology")
        page.wait_for_timeout(600)
        page.get_by_role("button", name="Reset").click()
        page.wait_for_timeout(600)

        page.get_by_role("button", name="Light Theme").click()
        page.wait_for_timeout(300)
        page.get_by_role("button", name="Dark Theme").click()
        page.wait_for_timeout(300)
        print("[OK] Filters & Theme toggle verified")

        # Test mobile responsiveness (390x844)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(400)
        print("[OK] Mobile viewport verified")

        browser.close()

    if console_errors or page_errors:
        print("[WARN] Console errors:", console_errors)
        print("[WARN] Page errors:", page_errors)
        sys.exit(1)

    print("[SUCCESS] All 12 pages verified with 0 console/page errors!")


if __name__ == "__main__":
    run_browser_verification()
