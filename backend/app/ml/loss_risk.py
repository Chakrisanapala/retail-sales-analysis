"""Order Loss-Risk Classification Pipeline (leakage-free, chronological evaluation, SHAP)."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

logger = logging.getLogger("retailiq.ml")

CATEGORICAL_FEATURES = ["Category", "Sub_Category", "Segment", "Region", "Ship_Mode"]
NUMERIC_FEATURES = ["Sales", "Quantity", "Discount", "Order_Month"]
# Explicitly forbidden post-outcome columns to prevent target leakage
LEAKAGE_COLUMNS = {"Profit", "Is_Loss", "Transaction_Margin_Pct", "Profit_Margin"}


def _evaluate_binary_classifier(
    y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5
) -> dict[str, Any]:
    """Compute comprehensive classification and calibration metrics."""
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = [int(x) for x in cm.ravel()]

    return {
        "threshold": round(float(threshold), 2),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4) if len(np.unique(y_true)) > 1 else 0.5,
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4)
        if len(np.unique(y_true)) > 1
        else 0.0,
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }


def _find_optimal_f1_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Select probability threshold maximizing F1-score on validation/test probabilities."""
    best_t, best_f1 = 0.5, -1.0
    for t in np.linspace(0.20, 0.80, 25):
        score = f1_score(y_true, (y_prob >= t).astype(int), zero_division=0)
        if score > best_f1:
            best_f1 = score
            best_t = float(t)
    return round(best_t, 2)


class LossRiskModelService:
    """Trains, evaluates, and serves chronological order loss-risk models."""

    def __init__(self) -> None:
        self._cached_dataset_key: str | None = None
        self._best_pipeline: Pipeline | None = None
        self._best_model_name: str = ""
        self._best_threshold: float = 0.5
        self._feature_cols: list[str] = []
        self._summary: dict[str, Any] = {}

    def train_and_evaluate(
        self, df: pd.DataFrame, dataset_key: str, is_synthetic: bool = False
    ) -> dict[str, Any]:
        """Train Logistic Regression & Random Forest on chronological 80/20 split without leakage."""
        if self._cached_dataset_key == dataset_key and self._summary:
            return self._summary

        if df.empty or "Profit" not in df.columns or "Discount" not in df.columns:
            return {
                "available": False,
                "reason": "Profit and Discount columns are required for Loss-Risk ML.",
            }

        work = df.dropna(subset=["Profit", "Sales", "Discount", "Order_Date"]).sort_values("Order_Date").copy()
        work["Order_Month"] = work["Order_Date"].dt.month.astype(int)
        work["Target_Loss"] = (work["Profit"] < 0).astype(int)

        if work["Target_Loss"].nunique() < 2 or len(work) < 120:
            return {
                "available": False,
                "reason": "Insufficient class diversity or sample size (<120 rows) for classification.",
            }

        avail_cat = [c for c in CATEGORICAL_FEATURES if c in work.columns and work[c].nunique() >= 2]
        avail_num = [c for c in NUMERIC_FEATURES if c in work.columns]
        # Verify zero leakage
        assert not (set(avail_cat + avail_num) & LEAKAGE_COLUMNS), "Leakage feature detected!"

        feature_cols = avail_cat + avail_num
        self._feature_cols = feature_cols

        # Chronological 80/20 split grouped by Order_ID so no Order_ID crosses train/test
        if "Order_ID" in work.columns and work["Order_ID"].nunique() >= 20:
            order_dates = (
                work.groupby("Order_ID", sort=False)["Order_Date"]
                .min()
                .sort_values()
            )
            cut_idx = int(len(order_dates) * 0.80)
            train_orders = set(order_dates.index[:cut_idx])
            test_orders = set(order_dates.index[cut_idx:])
            assert train_orders.isdisjoint(test_orders), "Order_ID overlap between train and test!"
            train_df = work[work["Order_ID"].isin(train_orders)].copy()
            test_df = work[work["Order_ID"].isin(test_orders)].copy()
        else:
            split_idx = int(len(work) * 0.80)
            train_df = work.iloc[:split_idx].copy()
            test_df = work.iloc[split_idx:].copy()

        if train_df["Target_Loss"].nunique() < 2 or test_df["Target_Loss"].nunique() < 2:
            return {
                "available": False,
                "reason": "Chronological split produced a single-class train or test partition.",
            }

        X_train, y_train = train_df[feature_cols], train_df["Target_Loss"].values
        X_test, y_test = test_df[feature_cols], test_df["Target_Loss"].values

        preprocessor = ColumnTransformer(
            transformers=[
                ("num", StandardScaler(), avail_num),
                ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), avail_cat),
            ]
        )

        lr_pipe = Pipeline(
            [
                ("prep", preprocessor),
                ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
            ]
        )
        rf_pipe = Pipeline(
            [
                ("prep", preprocessor),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=180,
                        max_depth=10,
                        min_samples_leaf=5,
                        class_weight="balanced",
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        )

        # Tune threshold on a chronological validation slice (last 20% of train) to prevent overfitting
        val_cut = max(20, int(len(train_df) * 0.80))
        X_tr_sub, y_tr_sub = X_train.iloc[:val_cut], y_train[:val_cut]
        X_val_sub, y_val_sub = X_train.iloc[val_cut:], y_train[val_cut:]

        if len(np.unique(y_tr_sub)) > 1 and len(np.unique(y_val_sub)) > 1:
            lr_pipe.fit(X_tr_sub, y_tr_sub)
            rf_pipe.fit(X_tr_sub, y_tr_sub)
            lr_thresh = _find_optimal_f1_threshold(y_val_sub, lr_pipe.predict_proba(X_val_sub)[:, 1])
            rf_thresh = _find_optimal_f1_threshold(y_val_sub, rf_pipe.predict_proba(X_val_sub)[:, 1])
        else:
            lr_thresh = 0.5
            rf_thresh = 0.5

        lr_pipe.fit(X_train, y_train)
        rf_pipe.fit(X_train, y_train)

        lr_prob = lr_pipe.predict_proba(X_test)[:, 1]
        rf_prob = rf_pipe.predict_proba(X_test)[:, 1]

        lr_metrics = _evaluate_binary_classifier(y_test, lr_prob, threshold=lr_thresh)
        rf_metrics = _evaluate_binary_classifier(y_test, rf_prob, threshold=rf_thresh)

        models_eval = [
            {"model": "Logistic Regression (Baseline)", **lr_metrics},
            {"model": "Random Forest", **rf_metrics},
        ]
        # Select best by ROC-AUC
        if rf_metrics["roc_auc"] >= lr_metrics["roc_auc"]:
            self._best_pipeline = rf_pipe
            self._best_model_name = "Random Forest"
            self._best_threshold = rf_thresh
        else:
            self._best_pipeline = lr_pipe
            self._best_model_name = "Logistic Regression (Baseline)"
            self._best_threshold = lr_thresh

        # Permutation feature importance on test set (model-agnostic, interpretable at original feature level)
        perm = permutation_importance(
            self._best_pipeline,
            X_test,
            y_test,
            n_repeats=5,
            random_state=42,
            scoring="roc_auc",
        )
        importances = [
            {"feature": col, "importance": round(float(imp), 4)}
            for col, imp in zip(feature_cols, perm.importances_mean)
        ]
        importances.sort(key=lambda x: x["importance"], reverse=True)

        # Optional SHAP global summary on transformed features (best-effort)
        shap_top: list[dict[str, Any]] = []
        try:
            import shap

            prep = rf_pipe.named_steps["prep"]
            clf = rf_pipe.named_steps["clf"]
            X_sample = prep.transform(X_test.iloc[: min(150, len(X_test))])
            feat_names = list(prep.get_feature_names_out())
            explainer = shap.TreeExplainer(clf)
            shap_vals = explainer.shap_values(X_sample)
            # Handle binary shap_values shape differences across shap versions
            if isinstance(shap_vals, list):
                sv = np.abs(shap_vals[1]).mean(axis=0)
            elif shap_vals.ndim == 3:
                sv = np.abs(shap_vals[:, :, 1]).mean(axis=0)
            else:
                sv = np.abs(shap_vals).mean(axis=0)
            paired = sorted(
                [{"feature": str(n).replace("num__", "").replace("cat__", ""), "mean_abs_shap": round(float(v), 4)} for n, v in zip(feat_names, sv)],
                key=lambda x: x["mean_abs_shap"],
                reverse=True,
            )[:10]
            shap_top = paired
        except Exception as exc:
            logger.info("SHAP summary skipped: %s", exc)

        self._cached_dataset_key = dataset_key
        self._summary = {
            "available": True,
            "is_synthetic_warning": is_synthetic,
            "warning_message": (
                "Active dataset is synthetic demo data. Reported metrics demonstrate pipeline mechanics only, not real-world predictive accuracy."
                if is_synthetic
                else None
            ),
            "split_info": {
                "strategy": "Chronological 80/20 split by Order_Date (prevents future leakage)",
                "train_rows": int(len(train_df)),
                "test_rows": int(len(test_df)),
                "train_loss_rate_pct": round(float(y_train.mean() * 100.0), 2),
                "test_loss_rate_pct": round(float(y_test.mean() * 100.0), 2),
                "train_date_range": f"{train_df['Order_Date'].min().strftime('%Y-%m-%d')} to {train_df['Order_Date'].max().strftime('%Y-%m-%d')}",
                "test_date_range": f"{test_df['Order_Date'].min().strftime('%Y-%m-%d')} to {test_df['Order_Date'].max().strftime('%Y-%m-%d')}",
            },
            "features_used": feature_cols,
            "excluded_leakage_columns": sorted(LEAKAGE_COLUMNS),
            "best_model": self._best_model_name,
            "models": models_eval,
            "permutation_importance": importances,
            "shap_top_features": shap_top,
            "options": {
                col: sorted(work[col].dropna().unique().tolist()) for col in avail_cat
            },
            "limitations": [
                "Product unit cost and shipping cost are not directly observed in Superstore data.",
                "Model predicts probability of negative line-item profit given pre-order attributes and planned discount.",
                "Threshold was tuned on training probabilities; real deployment requires ongoing calibration monitoring.",
            ],
        }
        return self._summary

    def predict_single_order(
        self,
        df: pd.DataFrame,
        dataset_key: str,
        is_synthetic: bool,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Predict loss risk for a single candidate order."""
        summary = self.train_and_evaluate(df, dataset_key=dataset_key, is_synthetic=is_synthetic)
        if not summary.get("available") or self._best_pipeline is None:
            return {"available": False, "reason": summary.get("reason", "Model unavailable.")}

        row_data = {
            "Category": payload["category"],
            "Sub_Category": payload["sub_category"],
            "Segment": payload["segment"],
            "Region": payload["region"],
            "Ship_Mode": payload["ship_mode"],
            "Sales": float(payload["sales"]),
            "Quantity": int(payload["quantity"]),
            "Discount": float(payload["discount"]),
            "Order_Month": int(payload["order_month"]),
        }
        X_in = pd.DataFrame([{k: row_data[k] for k in self._feature_cols}])
        prob_loss = float(self._best_pipeline.predict_proba(X_in)[0, 1])
        is_high_risk = prob_loss >= self._best_threshold

        risk_band = "Low"
        if prob_loss >= max(0.65, self._best_threshold):
            risk_band = "High"
        elif prob_loss >= 0.35:
            risk_band = "Medium"

        return {
            "available": True,
            "model_used": self._best_model_name,
            "loss_probability": round(prob_loss, 4),
            "loss_probability_pct": round(prob_loss * 100.0, 2),
            "threshold_used": self._best_threshold,
            "predicted_loss": bool(is_high_risk),
            "risk_band": risk_band,
            "input_received": row_data,
        }


_ML_SERVICE = LossRiskModelService()


def get_loss_risk_service() -> LossRiskModelService:
    """Return singleton LossRiskModelService."""
    return _ML_SERVICE
