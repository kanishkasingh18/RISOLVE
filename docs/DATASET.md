# RISOLVE Synthetic Dataset

This document describes the synthetic payment-risk dataset generated for RISOLVE Phase 1. 

**IMPORTANT: This dataset is entirely synthetic and contains no real Razorpay customer or payment data.**

## 1. Purpose
The dataset is designed to provide realistic, structured, and reproducible transaction data for training the ML risk model (Phase 2) and providing context to the AI risk agent (Phase 6). It simulates realistic behaviors where risk signals and trust context interact.

## 2. Generation Logic & Temporal Integrity
To strictly prevent temporal data leakage, the generator simulates time chronologically. Historical features (e.g., `customer_transaction_count`, `merchant_historical_risk_rate`) are computed using *only* transactions that occurred strictly before the current timestamp. State counters are isolated from future data.

## 3. Database Schema

### `merchants`
Represents the sellers/businesses.
- **Identifiers:** `merchant_id`
- **Features:** `category`, `business_size`, `age_days`
- **Analytics:** `total_transactions`, `average_transaction_amount`

### `customers`
Represents the buyers.
- **Identifiers:** `customer_id`
- **Features:** `age_days`, `account_created_at`
- **Analytics:** `total_transactions`, `successful_transactions`, `failed_transactions`, `refund_count`, `dispute_count`, `device_count`

### `transactions`
The core dataset used for ML training and evaluation.

#### A. Temporal Context Features (Pre-Transaction)
*These features describe the state of the entity exactly before the transaction occurred. They are intended as primary ML inputs.*
- `customer_transaction_count`: Total prior transactions by this customer.
- `customer_success_count`, `customer_failed_count`, `customer_dispute_count`: Prior behavioral counts.
- `customer_average_amount`, `merchant_average_amount`: Historical averages.
- `transaction_velocity_10m`, `transaction_velocity_1h`: Number of transactions in the preceding time windows.
- `merchant_historical_risk_rate`, `historical_risk_rate`: Rate of risky transactions prior to this event.
- `refund_history`, `chargeback_history`: Prior counts.

#### B. Transaction Features (At-Transaction)
*These features are available at the time of processing.*
- `amount`, `payment_method`
- `device_age_days`, `is_new_device`, `is_new_payment_instrument`
- `location_distance_km`
- `amount_deviation_ratio`: Current amount / Customer historical average.

#### C. Target Label
- `risk_label`: (0 = Legitimate, 1 = Risky). This is the **Ground Truth**, not an ML prediction.

#### D. Outcomes (Post-Transaction)
*DO NOT use these as ML inputs for risk scoring.*
- `was_refunded`, `was_chargebacked`: The eventual outcome of this specific transaction.

#### E. Metadata
- `scenario_type`: Internal tracking for the synthetic scenario used to generate the row.
- `risk_reason_codes`: JSON array of structured strings describing the risk signals present (e.g., `["amount_anomaly", "new_device"]`).

## 4. Legitimate Anomalies
The dataset intentionally includes transactions where high risk signals intersect with high trust context resulting in a *Legitimate* ground truth (e.g. `legitimate_high_value`). This ensures the model learns the value of context, not just simple anomaly thresholding.

## 5. Demo Scenarios
Exactly 5 deterministic demo scenarios are injected into the dataset to guarantee specific evaluation cases:
- `DEMO-RS-001`: High risk signals + strong trust → Legitimate
- `DEMO-RS-002`: High risk signals + weak trust → Risky
- `DEMO-RS-003`: Low risk + strong trust → Legitimate
- `DEMO-RS-004`: Conflicting evidence → Legitimate (Borderline)
- `DEMO-RS-005`: Subtle suspicious behavior → Risky

## 6. Reproducibility
The exact dataset can be reproduced using:
```bash
python scripts/generate_data.py --transactions 20000 --customers 800 --merchants 75 --risk-rate 0.12 --seed 42
```
