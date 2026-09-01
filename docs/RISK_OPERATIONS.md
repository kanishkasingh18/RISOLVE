# RISOLVE — Risk Operations & Human-in-the-Loop Architecture (Phase 9)

## 1. Architectural Overview
Phase 9 transforms RISOLVE into an advisory, human-in-the-loop risk operations platform. It decouples automated risk detection and AI reasoning from human review decisions, final case outcomes, and operational feedback loops.

---

## 2. Core Architectural Principle
$$\text{ML Risk Probability} \neq \text{AI Recommendation} \neq \text{Human Decision} \neq \text{Final Case Outcome}$$

- **ML Risk Probability**: Pure statistical probability output generated strictly by the Phase 2 Random Forest model.
- **AI Recommendation**: Evidence-grounded advisory action recommended by Phase 4 reasoning and Phase 6 resolution modules.
- **Human Decision**: Explicit operational choice recorded by a human risk analyst (`ALLOW`, `REQUEST_VERIFICATION`, `MANUAL_REVIEW`, `ESCALATE`, `CONFIRM_RISK`).
- **Final Case Outcome**: The ground-truth operational outcome recorded post-investigation (`PENDING`, `VERIFIED_LEGITIMATE`, `CONFIRMED_RISK`, `INSUFFICIENT_EVIDENCE`).

---

## 3. Human Decision & Override Workflow
1. **Decision Options**:
   - `ALLOW`: Approve the transaction.
   - `REQUEST_VERIFICATION`: Prompt account holder or merchant for identity/delivery proof.
   - `MANUAL_REVIEW`: Hold for secondary analyst review.
   - `ESCALATE`: Escalate to senior risk operations manager.
   - `CONFIRM_RISK`: Mark as confirmed risky activity.
2. **Override Detection**:
   - If the human decision matches the AI recommendation bucket, `ai_human_agreement` is set to `True`.
   - If the human decision differs from the AI recommendation, `ai_human_agreement` is set to `False` and an **Override Reason** is required (`STRONG_TRUST_EVIDENCE`, `INSUFFICIENT_RISK_EVIDENCE`, `CUSTOMER_VERIFIED`, `ADDITIONAL_EVIDENCE_AVAILABLE`, `FALSE_POSITIVE_SUSPECTED`, `BUSINESS_CONTEXT`, `OTHER`).

---

## 4. Append-Only Audit Trail
Every lifecycle transition and human action emits an immutable `CaseAuditEvent` record storing:
- `timestamp`
- `actor_type` (`SYSTEM`, `AI`, `HUMAN`)
- `event_type` (`CASE_CREATED`, `INVESTIGATION_STARTED`, `INVESTIGATION_READY`, `AI_ASSESSMENT_GENERATED`, `RESOLUTION_GENERATED`, `HUMAN_DECISION_RECORDED`, `AI_RECOMMENDATION_OVERRIDDEN`, `FINAL_OUTCOME_RECORDED`, `FEEDBACK_SUBMITTED`)
- `description`

The audit trail is append-only from the application layer to guarantee complete auditability for compliance.

---

## 5. Reviewer Feedback & Operational Learning
Reviewers evaluate which evidence items (`AMOUNT_PATTERN`, `VELOCITY_PATTERN`, `DEVICE_SIGNAL`, `LOCATION_SIGNAL`, `CUSTOMER_HISTORY`, `SIMILAR_CASES`, etc.) were most impactful and rate AI recommendation utility (`YES`, `PARTIALLY`, `NO`).

> [!IMPORTANT]
> Reviewer feedback and human overrides provide operational analytics only. They **DO NOT** trigger automatic model retraining or alter trained ML model artifacts.

---

## 6. Risk Operations Analytics
Available via `GET /api/risk-operations/analytics` and the **Risk Operations Console**:
- **Agreement & Override Rates**: Percentage of reviewed cases where human decisions agreed with vs. overridden AI recommendations.
- **Review Speed**: Average review duration in seconds.
- **Priority & Outcome Breakdown**: Aggregated case counts by Case Intelligence priority tier (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`) and outcome status.
- **Potential False Positives**: Cases where ML predicted risk ($\text{probability} \ge 0.4$) but human review confirmed `VERIFIED_LEGITIMATE`.
- **Potential Missed Risks**: Cases where ML predicted low risk ($\text{probability} < 0.4$) but human review confirmed `CONFIRMED_RISK`.

---

## 7. Strict Safety Boundaries
- **No Automatic Financial Actions**: RISOLVE never executes payment blocks, refunds, chargebacks, or external financial API calls automatically.
- **No ML Retraining**: The Phase 2 model artifact and historical transaction labels remain 100% untouched.
- **Human-in-the-Loop**: All final decisions require explicit human confirmation.
