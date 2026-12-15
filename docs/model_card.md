# RetailIQ — Model Card: Order Loss-Risk Classifier

## 1. Intended Use
- **Task:** Binary classification predicting whether a candidate retail order line item will generate negative profit (`Profit < 0`).
- **Users:** Pricing analysts, sales managers, and category managers reviewing high-discount quotes.

## 2. Features & Leakage Prevention
- **Pre-decision inputs only:** `Category`, `Sub_Category`, `Segment`, `Region`, `Ship_Mode`, `Sales`, `Quantity`, `Discount`, `Order_Month`.
- **Explicitly excluded:** `Profit`, `Is_Loss`, `Transaction_Margin_Pct`, `Profit_Margin` (post-outcome variables).

## 3. Evaluation Protocol
- **Split:** Chronological 80/20 split sorted by `Order_Date` (prevents future data leakage).
- **Models:** Logistic Regression (`class_weight="balanced"`) baseline vs. Random Forest (`n_estimators=180`, `max_depth=10`, `class_weight="balanced"`).
- **Metrics:** Precision, Recall, F1-score, ROC-AUC, PR-AUC, Brier Score, Confusion Matrix, and Permutation Feature Importance.

## 4. Limitations & Ethical Considerations
- Direct product unit cost and carrier shipping cost are not observed in Sample Superstore.
- When running in **Synthetic Demo** mode, a prominent warning is displayed and metrics must not be interpreted as real-world predictive performance.
