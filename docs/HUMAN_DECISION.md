# RISOLVE — Human Decision & Outcome Architecture (Phase 10)

## 1. Overview
Phase 10 introduces the human decision, final outcome, reviewer feedback, and append-only case audit trail layer to RISOLVE. It guarantees human control over all final operational decisions while keeping ML probabilities and ground-truth model predictions completely preserved.

---

## 2. Core Operational Principle
$$\text{AI Recommendation} \neq \text{Human Decision} \neq \text{Final Case Outcome}$$

The system enforces clear conceptual and technical separation between:
1. **AI Recommendation**: Advisory action output from AI risk reasoning (`MANUAL_REVIEW`, `HOLD_FOR_ADDITIONAL_EVIDENCE`, `REQUEST_CUSTOMER_VERIFICATION`, `ALLOW_TRANSACTION`, `HIGH_RISK`).
2. **Human Decision**: Explicit action chosen by human risk analyst (`ALLOW`, `REQUEST_VERIFICATION`, `MANUAL_REVIEW`, `HOLD_FOR_EVIDENCE`, `ESCALATE`, `CONFIRM_RISK`).
3. **Final Case Outcome**: Evaluated final state of the transaction (`PENDING`, `VERIFIED_LEGITIMATE`, `CONFIRMED_RISK`, `INSUFFICIENT_EVIDENCE`).

---

## 3. Server-Side Agreement & Override Enforcement
- **Agreement Calculation**: The backend normalizes the AI recommendation and Human decision into canonical buckets to determine `ai_human_agreement` (`True` / `False`).
- **Mandatory Override Reason**: If `human_decision != ai_recommendation`, the backend enforces that an `override_reason` is supplied (`STRONG_TRUST_EVIDENCE`, `INSUFFICIENT_RISK_EVIDENCE`, `CUSTOMER_VERIFIED`, `ADDITIONAL_EVIDENCE_AVAILABLE`, `FALSE_POSITIVE_SUSPECTED`, `BUSINESS_CONTEXT`, `OTHER`). If missing, the API rejects the request with HTTP 400 Bad Request.

---

## 4. Preservation of ML Model Predictions & Probabilities
> [!IMPORTANT]
> **Why ML predictions are never modified**:
> Machine Learning probabilities ($\text{ml\_risk\_probability}$) represent purely mathematical models trained on historical data. Modifying probabilities or automatic relabeling based on operational review would create feedback loops and ruin evaluation metrics.
>
> - `ml_risk_probability` before workflow == `ml_risk_probability` after workflow (e.g. $0.72 = 0.72$).
> - No automatic financial actions (blocking, refunds, chargebacks) are triggered.

---

## 5. Append-Only Audit Trail
Every lifecycle event is recorded in the `CaseAuditEvent` table:
- `CASE_CREATED`: Initial risk case creation.
- `INVESTIGATION_STARTED`: Reviewer initiates evidence gathering.
- `INVESTIGATION_READY`: Case context and risk score assembled.
- `AI_ASSESSMENT_GENERATED`: AI reasoning completes recommendation.
- `HUMAN_DECISION_RECORDED`: Reviewer records decision.
- `AI_RECOMMENDATION_OVERRIDDEN`: Emitted when human decision differs from AI recommendation.
- `FINAL_OUTCOME_RECORDED`: Final outcome established.
- `FEEDBACK_SUBMITTED`: Operational feedback logged.

Audit records preserve chronological order and cannot be overwritten or deleted from the application layer.

---

## 6. Reviewer Feedback & Operational Categories
Reviewers supply feedback to measure AI utility (`VERY_USEFUL`, `USEFUL`, `PARTIALLY_USEFUL`, `NOT_USEFUL`) and select useful evidence categories:
- Transaction History
- Customer History
- Merchant Context
- Device Information
- Location Information
- Payment Instrument
- Transaction Velocity
- Behavioral History
- Other

---

## 7. API Endpoints
- `POST /api/cases/{transaction_id}/decision` — Submit human decision & override reason.
- `POST /api/cases/{transaction_id}/outcome` — Set final case outcome.
- `POST /api/cases/{transaction_id}/feedback` — Submit reviewer feedback.
- `GET /api/cases/{transaction_id}/audit` — Fetch append-only audit trail.

---

## 8. Safety & Compliance Boundaries
- **Advisory Only**: System provides decision support without automated payment execution.
- **No Automatic Relabeling**: ML models and dataset ground-truth labels remain untouched.
- **No Automatic Financial Calls**: Zero payment gateway, refund, or blocking API integrations.
