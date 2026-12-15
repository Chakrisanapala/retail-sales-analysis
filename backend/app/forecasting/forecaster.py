"""Chronological sales forecasting with baselines, backtesting, and model selection."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from statsmodels.tsa.holtwinters import ExponentialSmoothing

logger = logging.getLogger("retailiq.forecasting")


def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, and WAPE (%)."""
    mae = float(np.mean(np.abs(y_true - y_pred)))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    denom = float(np.sum(np.abs(y_true)))
    wape = float(np.sum(np.abs(y_true - y_pred)) / denom * 100.0) if denom > 0 else 0.0
    return {"mae": round(mae, 2), "rmse": round(rmse, 2), "wape_pct": round(wape, 2)}


def _fit_predict_ridge(train_y: np.ndarray, train_dates: pd.DatetimeIndex, steps: int) -> np.ndarray:
    """Feature-based Ridge regression using lags 1..3, time index, and cyclical month."""
    if len(train_y) < 6:
        return np.repeat(float(train_y[-1]), steps)

    X_rows, y_rows = [], []
    for i in range(3, len(train_y)):
        m = train_dates[i].month
        X_rows.append(
            [
                train_y[i - 1],
                train_y[i - 2],
                train_y[i - 3],
                i,
                np.sin(2 * np.pi * m / 12.0),
                np.cos(2 * np.pi * m / 12.0),
            ]
        )
        y_rows.append(train_y[i])

    model = Ridge(alpha=10.0)
    model.fit(np.array(X_rows), np.array(y_rows))

    history = list(train_y)
    last_date = train_dates[-1]
    preds = []
    for step in range(1, steps + 1):
        fut_date = last_date + pd.DateOffset(months=step)
        m = fut_date.month
        idx = len(train_y) + step - 1
        feats = np.array(
            [
                [
                    history[-1],
                    history[-2],
                    history[-3],
                    idx,
                    np.sin(2 * np.pi * m / 12.0),
                    np.cos(2 * np.pi * m / 12.0),
                ]
            ]
        )
        pred = max(0.0, float(model.predict(feats)[0]))
        preds.append(pred)
        history.append(pred)
    return np.array(preds)


def _fit_predict_ets(train_y: np.ndarray, steps: int) -> np.ndarray:
    """Exponential Smoothing (Holt-Winters) with safe fallback."""
    try:
        if len(train_y) >= 24:
            model = ExponentialSmoothing(
                train_y, trend="add", seasonal="add", seasonal_periods=12, initialization_method="estimated"
            ).fit(optimized=True)
        elif len(train_y) >= 8:
            model = ExponentialSmoothing(
                train_y, trend="add", seasonal=None, initialization_method="estimated"
            ).fit(optimized=True)
        else:
            return np.repeat(float(np.mean(train_y[-3:])), steps)
        return np.maximum(0.0, np.asarray(model.forecast(steps), dtype=float))
    except Exception as exc:
        logger.warning("ETS fit failed, falling back to moving average: %s", exc)
        return np.repeat(float(np.mean(train_y[-3:])), steps)


def run_sales_forecast(
    df: pd.DataFrame,
    horizon_months: int = 6,
    test_months: int = 6,
    category: str | None = None,
    region: str | None = None,
) -> dict[str, Any]:
    """Run chronological backtesting across baseline and ML/statistical models and forecast future months."""
    if df.empty or "Order_Date" not in df.columns:
        return {"available": False, "reason": "No date/sales records available."}

    work = df.copy()
    if category and "Category" in work.columns:
        work = work[work["Category"] == category]
    if region and "Region" in work.columns:
        work = work[work["Region"] == region]

    if work.empty:
        return {"available": False, "reason": "No records match the selected forecasting scope."}

    monthly = work.set_index("Order_Date")["Sales"].resample("MS").sum().fillna(0.0)
    if len(monthly) < 12:
        return {
            "available": False,
            "reason": f"At least 12 monthly periods required for chronological backtesting (found {len(monthly)}).",
        }

    effective_test = min(test_months, max(2, len(monthly) // 5))
    effective_val = min(effective_test, max(2, (len(monthly) - effective_test) // 4))
    train = monthly.iloc[: -(effective_val + effective_test)]
    val = monthly.iloc[-(effective_val + effective_test) : -effective_test]
    train_val = monthly.iloc[:-effective_test]
    test = monthly.iloc[-effective_test:]

    def _run_models(tr: pd.Series, steps: int) -> dict[str, np.ndarray]:
        tr_y = tr.values.astype(float)
        out: dict[str, np.ndarray] = {
            "Naive": np.repeat(float(tr_y[-1]), steps),
            "Moving Average (3M)": np.repeat(float(np.mean(tr_y[-min(3, len(tr_y)) :])), steps),
            "Exponential Smoothing": _fit_predict_ets(tr_y, steps),
            "Ridge Lag-Calendar": _fit_predict_ridge(tr_y, tr.index, steps),
        }
        if len(tr_y) >= 12:
            out["Seasonal Naive"] = np.array([float(tr_y[-12 + (i % 12)]) for i in range(steps)])
        return out

    # Step 1: Select best model on validation window (NOT on final test data!)
    val_preds = _run_models(train, len(val))
    val_y = val.values.astype(float)
    val_scores = {name: _compute_metrics(val_y, p)["wape_pct"] for name, p in val_preds.items()}
    best_model_name = min(val_scores, key=lambda k: val_scores[k])

    # Step 2: Refit on train+val and evaluate unbiased performance on held-out test window
    models_preds = _run_models(train_val, len(test))
    test_y = test.values.astype(float)

    leaderboard = []
    for name, preds in models_preds.items():
        m = _compute_metrics(test_y, preds)
        leaderboard.append(
            {
                "model": name,
                "val_wape_pct": val_scores.get(name),
                **m,
            }
        )

    leaderboard.sort(key=lambda x: x["wape_pct"])

    # Refit best model on full series for future forecast
    full_y = monthly.values.astype(float)
    if best_model_name == "Naive":
        fut_preds = np.repeat(float(full_y[-1]), horizon_months)
    elif best_model_name == "Seasonal Naive":
        fut_preds = np.array([float(full_y[-12 + (i % 12)]) for i in range(horizon_months)])
    elif best_model_name == "Moving Average (3M)":
        fut_preds = np.repeat(float(np.mean(full_y[-3:])), horizon_months)
    elif best_model_name == "Exponential Smoothing":
        fut_preds = _fit_predict_ets(full_y, horizon_months)
    else:
        fut_preds = _fit_predict_ridge(full_y, monthly.index, horizon_months)

    # Residual-based uncertainty interval (scaled by sqrt(step))
    best_test_preds = models_preds[best_model_name]
    resid_std = float(np.std(test_y - best_test_preds, ddof=1)) if len(test_y) > 1 else float(np.std(full_y) * 0.15)
    last_date = monthly.index[-1]

    forecast_rows = []
    for step in range(1, horizon_months + 1):
        f_date = last_date + pd.DateOffset(months=step)
        pred_val = float(fut_preds[step - 1])
        half_width_80 = 1.28 * resid_std * np.sqrt(1 + 0.1 * (step - 1))
        half_width_95 = 1.96 * resid_std * np.sqrt(1 + 0.1 * (step - 1))
        forecast_rows.append(
            {
                "period": f_date.strftime("%Y-%m"),
                "forecast": round(pred_val, 2),
                "lower_80": round(max(0.0, pred_val - half_width_80), 2),
                "upper_80": round(pred_val + half_width_80, 2),
                "lower_95": round(max(0.0, pred_val - half_width_95), 2),
                "upper_95": round(pred_val + half_width_95, 2),
            }
        )

    historical_rows = [
        {
            "period": dt.strftime("%Y-%m"),
            "actual": round(float(val), 2),
            "split": "test" if dt in test.index else "train",
            "backtest_pred": round(float(best_test_preds[list(test.index).index(dt)]), 2)
            if dt in test.index
            else None,
        }
        for dt, val in monthly.items()
    ]

    return {
        "available": True,
        "scope": {"category": category or "All", "region": region or "All"},
        "split_summary": {
            "total_months": int(len(monthly)),
            "train_months": int(len(train)),
            "val_months": int(len(val)),
            "test_months": int(len(test)),
            "train_range": f"{train.index[0].strftime('%Y-%m')} to {train.index[-1].strftime('%Y-%m')}",
            "val_range": f"{val.index[0].strftime('%Y-%m')} to {val.index[-1].strftime('%Y-%m')}",
            "test_range": f"{test.index[0].strftime('%Y-%m')} to {test.index[-1].strftime('%Y-%m')}",
            "selection_criterion": "Lowest WAPE on chronological validation window",
        },
        "best_model": best_model_name,
        "leaderboard": leaderboard,
        "historical": historical_rows,
        "forecast": forecast_rows,
        "limitations": [
            "Monthly aggregation smooths intra-month promotional spikes.",
            "Uncertainty intervals assume backtest residual variance remains stationary across the forecast horizon.",
            "External macroeconomic, marketing spend, and inventory shocks are not observed in transaction history.",
        ],
    }
