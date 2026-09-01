# Risk Detection Engine (Phase 2)

## 1. Problem Definition
The objective of Phase 2 was to build a credible, transparent, and robust baseline ML classifier capable of scoring transaction risk. The model outputs a `risk_probability` between 0 and 1, focusing on differentiating genuine risk (e.g., velocity bursts, device anomalies) from legitimate anomalies (e.g., high-value legitimate purchases, legitimate travel).

## 2. Dataset Used
- **Total Transactions:** 20,000
- **Total Customers:** 800
- **Total Merchants:** 75
- **Class Balance:** ~11.9% Risky, ~88.1% Legitimate
- The dataset incorporates synthetic historical transaction patterns and stateful features over a simulated 90-day period.

## 3. Feature Selection
The model relies heavily on behavioral and historical signals, avoiding generic identifiers.

**Included Features:**
- **Numerical/Continuous:** amount, hour_of_day, customer_transaction_count, customer_success_count, customer_failed_count, customer_dispute_count, customer_average_amount, customer_tenure_days, previous_success_rate, previous_transaction_count, previous_dispute_count, historical_behavior_consistency, historical_risk_rate, merchant_average_amount, merchant_historical_risk_rate, merchant_customer_relationship_days, transaction_velocity_10m, transaction_velocity_1h, amount_deviation_ratio, device_age_days, location_distance_km, device_risk_indicator, location_anomaly_score, payment_instrument_risk, behavior_change_score
- **Categorical:** payment_method
- **Boolean:** is_unusual_hour, is_new_device, is_new_payment_instrument, known_device, known_payment_instrument

## 4. Excluded Fields (Prevention of Leakage)
To prevent data leakage and meaningless identifier memorization, the following fields were explicitly excluded before modeling:
- `id`, `transaction_id`, `merchant_id`, `customer_id` (Prevent ID memorization)
- `timestamp` (Avoid time-series exact mapping)
- `status`, `was_refunded`, `was_chargebacked` (Outcome leakage, not known at transaction time)
- `scenario_type`, `risk_reason_codes` (Rule-based metadata leaks)
- `risk_label` (Target variable)

## 5. Temporal Split
A strict chronological split based on transaction generation order (simulated time) was utilized:
- **Train (Earliest 70%):** 14,000 transactions
- **Validation (Next 15%):** 3,000 transactions
- **Test (Latest 15%):** 3,000 transactions

This realistically mimics how a risk model is deployed to catch *future* unseen transactions.

## 6. Preprocessing
A Scikit-Learn `ColumnTransformer` is used inside a `Pipeline`:
- **StandardScaler**: Applied to all continuous numerical and boolean features.
- **OneHotEncoder**: Applied to the categorical `payment_method` with `handle_unknown='ignore'`.
Fit was performed strictly on the Training Set to avoid leaking test distributions.

## 7. Models Evaluated
- **Logistic Regression**: Linear baseline with `class_weight='balanced'`.
- **Random Forest Classifier**: Non-linear ensemble (100 estimators) with `class_weight='balanced'`.

Both achieved comparable and highly effective AUC metrics (>0.99) on the validation set, but Random Forest was chosen as the final model due to its robustness against scale variance and ability to capture non-linear feature interactions (e.g., velocity combined with specific devices).

## 8. Class Imbalance Strategy
Instead of synthetic oversampling (SMOTE) which can distort realistic cluster boundaries, we relied on `class_weight='balanced'` in the scikit-learn implementations. This natively boosts the importance of the minority "risky" class during the loss computation of both Logistic Regression and Random Forest models.

## 9. Threshold Selection
Instead of assuming a `0.5` probability threshold, we evaluated thresholds `[0.3, 0.4, 0.5, 0.6, 0.7, 0.8]` on the **Validation Set**.
- Threshold 0.4 was selected because it optimized the F1-score while maintaining a virtually zero false positive rate and a very low false negative rate (FP: 1, FN: 29 on the Validation Set).

## 10. Metrics (Test Set)
- **Precision:** 1.000
- **Recall:** 0.940
- **F1 Score:** 0.969
- **ROC-AUC:** 0.992
- **PR-AUC:** 0.973

## 11. Confusion Matrix (Test Set)
- **True Negatives (TN):** 2635
- **False Positives (FP):** 0
- **False Negatives (FN):** 22
- **True Positives (TP):** 343

## 12. Feature Importance (Top 10)
1. `historical_behavior_consistency`: ~0.49
2. `transaction_velocity_1h`: ~0.08
3. `transaction_velocity_10m`: ~0.06
4. `is_new_payment_instrument`: ~0.06
5. `known_payment_instrument`: ~0.06
6. `payment_instrument_risk`: ~0.05
7. `amount`: ~0.02
8. `hour_of_day`: ~0.015
9. `amount_deviation_ratio`: ~0.014
10. `merchant_average_amount`: ~0.013

## 13. Legitimate Anomaly Performance
A critical requirement was avoiding False Positives on explicitly generated legitimate anomalies:
- `legitimate_unusual_time`: Flagged 0/501 (0.0% False Positive Rate)
- `legitimate_new_device`: Flagged 0/557 (0.0% False Positive Rate)
- `legitimate_travel`: Flagged 0/505 (0.0% False Positive Rate)
- `legitimate_high_value`: Flagged 0/548 (0.0% False Positive Rate)

The model successfully distinguishes between genuine risk indicators and safe situational anomalies.

## 14. Demo-Case Predictions
- **DEMO-RS-001** (Legit High Value): Predicted 0 (Prob 0.170)
- **DEMO-RS-002** (Multi-Anomaly Risk): Predicted 1 (Prob 0.990)
- **DEMO-RS-003** (Normal): Predicted 0 (Prob 0.000)
- **DEMO-RS-004** (Conflicting Evidence): Predicted 1 (Prob 0.820) *Conservatively flagged as risk by model due to conflicting signals.*
- **DEMO-RS-005** (Subtle Risk): Predicted 1 (Prob 0.990)

## 15. Limitations
- The synthetic dataset contains highly deterministic distributions for historical features, making the Random Forest model exceptionally accurate (>0.99 AUC). In a production environment with noisy data, AUC would likely fall to 0.85-0.90.
- `DEMO-RS-004` (conflicting evidence) was originally seeded as legitimate but looks suspiciously risky enough that the ML model classified it as risky (0.82 probability). This perfectly illustrates the need for Phase 3 (Human-like reasoning context).

## 16. Reproducibility Instructions
To rebuild the exact model and metadata artifacts, simply execute:
```bash
python scripts/train_risk_model.py
```
This script handles the chronological split, threshold tuning, and saves the `.joblib` model object to `backend/app/ml/risk_model.joblib`.
