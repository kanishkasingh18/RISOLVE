# Context & Evidence Investigation Engine (Phase 3)

## 1. Purpose
The Investigation Engine acts as the bridge between statistical machine learning (Phase 2) and future human/AI reasoning layers (Phase 3+). It acknowledges that a high ML risk score alone is insufficient to block a transaction in a robust, customer-friendly payment system. This layer programmatically gathers risk evidence, trust evidence, context, and explicitly flags structural conflicts.

## 2. Investigation Architecture
The architecture separates ML execution from evidence generation:
`Transaction ID -> Fetch Data -> Call ML Service -> Rule-based Evidence Extraction -> Conflict Detection -> InvestigationCase JSON`

The evidence layer is **deterministic** and explicitly avoids generating LLM explanations. It does not manipulate the database or override the ML risk probability; it merely provides context for it.

## 3. Evidence Types

### Risk Evidence
Identifies statistical deviations mapped to understandable vectors. Evidence severity is purely rule-based.
- `amount_anomaly`: High deviation from customer average.
- `velocity_anomaly`: Rapid succession of transactions.
- `new_device`: First use of a device.
- `new_payment_instrument`: First use of a card/payment method.
- `location_anomaly`: High distance from expected geography.
- `device_risk`: Device flagged as statistically risky.

### Trust Evidence
Identifies established trust signals that could mitigate risk evidence.
- `long_customer_history`: Customer tenure length.
- `high_success_rate`: Proven payment success history.
- `no_previous_disputes`: Clean dispute history.
- `known_device`: Reused, proven hardware.
- `known_payment_instrument`: Reused, proven payment method.
- `stable_behavior`: Historical consistency metric.
- `established_merchant_relationship`: Specific trust with the current merchant.

### Context Evidence
Neutral operational data (e.g., specific merchant age, customer city, transaction amount) passed along to provide situational awareness.

### Missing Evidence
Operational signals that would be beneficial but are currently unavailable (e.g., `customer_confirmation_unavailable`).

## 4. Conflict Detection
A core feature of the Investigation Engine is its ability to raise the `conflicting_evidence` flag. 
- **Rule**: If a transaction has at least one **High/Medium** Risk Evidence signal AND at least three **High** Trust Evidence signals, it is flagged as conflicting.
- **Why?**: These are borderline cases (like `DEMO-RS-004`) where raw ML heavily penalizes anomalous behavior, but the customer's history strongly suggests they are trustworthy. This explicitly queues the case for advanced reasoning rather than auto-blocking.

## 5. API Endpoint
**GET `/api/investigations/{transaction_id}`**

Returns the serialized `InvestigationCase` JSON containing the original `risk_assessment`, the structured `risk_evidence` and `trust_evidence` lists, context blocks, and flags for conflict and missing evidence.

## 6. Limitations
- Evidence strengths (low, medium, high) are currently fixed heuristics based on standard anomaly thresholds.
- Missing evidence is statically listed. In a production environment, this would dynamically check log aggregators or authentication services.
