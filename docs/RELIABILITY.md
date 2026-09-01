# RISOLVE — Production-Grade Case Lifecycle, Persistence & Reliability Guide

## 1. Executive Summary
This document establishes the production-grade reliability architecture, state machine invariants, database transaction safety, idempotency guarantees, audit trail append-only integrity, SSE reconnection behavior, and financial safety boundaries for the RISOLVE platform.

---

## 2. Case State Machine Transition Matrix

RISOLVE enforces a strict, single-direction lifecycle for risk investigation cases:

$$\text{NEW} \longrightarrow \text{INVESTIGATING} \longrightarrow \text{REVIEW\_READY} \longrightarrow \text{REVIEWED}$$

### Transition Rules Table:

| Current Status | Target Status | Transition Result | Rationale / Behavior |
|---|---|---|---|
| `NEW` | `INVESTIGATING` | **ALLOWED** | Investigation workflow initiated |
| `INVESTIGATING` | `REVIEW_READY` | **ALLOWED** | Context evidence package prepared for reviewer |
| `REVIEW_READY` | `REVIEWED` | **ALLOWED** | Human review decision submitted |
| `status` | `status` | **IDEMPOTENT NO-OP** | Returns existing case without modifying DB or emitting events |
| `NEW` | `REVIEWED` | **REJECTED (400)** | Cannot skip investigation and evidence collection |
| `NEW` | `REVIEW_READY` | **REJECTED (400)** | Cannot bypass investigation phase |
| `REVIEWED` | `INVESTIGATING` | **REJECTED (400)** | Completed human decisions cannot be reset |
| `REVIEWED` | `NEW` | **REJECTED (400)** | Protected state; status reset forbidden |

Implemented in `app.services.cases.validate_case_transition(old_status, new_status)`.

---

## 3. Database Persistence Strategy & Commit Ordering

To prevent corrupting UI state or broadcasting phantom events to connected browser clients, RISOLVE strictly adheres to:

$$\mathbf{\text{DATABASE COMMIT SUCCESS} \longrightarrow \text{THEN PUBLISH REALTIME EVENT}}$$

### Workflow Boundary:
1. Validate input payload & permissions server-side.
2. Execute SQLAlchemy database mutation (`db.add()`, `db.commit()`, `db.refresh()`).
3. Append `CaseAuditEvent` record to SQLite database inside same transaction.
4. **On DB Success**: Execute `publish_event_sync(...)` to broadcast SSE envelope to active clients.
5. **On DB Failure**: Trigger `db.rollback()`, suppress realtime event emission, log server exception, and return standard JSON HTTP 400/500 error response.

---

## 4. Idempotency Guarantees

All state-modifying API endpoints are idempotent against rapid duplicate clicks, network retries, or browser refreshes:

- **`POST /api/cases/{id}/investigate`**: If case is already `REVIEW_READY` or `REVIEWED`, returns the existing case without appending duplicate `INVESTIGATION_READY` audit entries or publishing duplicate SSE events.
- **`POST /api/cases/{id}/decision`**: If identical `human_decision`, `decision_reason`, and `override_reason` are submitted for an already `REVIEWED` case, returns the existing case without duplicating `HUMAN_DECISION_RECORDED` or `AI_RECOMMENDATION_OVERRIDDEN` audit events.
- **`POST /api/cases/{id}/outcome`**: If incoming `final_outcome == case.final_outcome`, safe no-op.
- **`POST /api/cases/{id}/feedback`**: If feedback matches existing fields, safe no-op.

---

## 5. Override Reason Integrity

Server-side validation strictly enforces:
$$\text{If } \text{human\_decision} \neq \text{AI\_recommendation} \implies \text{override\_reason is mandatory}$$

If `override_reason` is missing when overriding AI recommendation, `record_human_decision` raises `ValueError("An override_reason is required when overriding the AI recommendation.")`, returning HTTP 400 Bad Request.

---

## 6. Audit Trail Append-Only Integrity

- **Model**: `CaseAuditEvent` table in SQLite database.
- **Invariants**: Append-only chronological event log. Normal workflow operations never delete, edit, or overwrite existing audit records.
- **Traceability**: Each audit event records `event_type`, `actor_type` (`SYSTEM`, `AI`, `HUMAN`), `event_timestamp`, `transaction_id`, and `case_id`.

---

## 7. Realtime SSE State Synchronization & REST Fallback

- **Primary Transport**: Server-Sent Events (`GET /api/events/stream`).
- **Client React Context**: `RealtimeContext` maintains a single shared connection with connection telemetry (`CONNECTED`, `CONNECTING`, `RECONNECTING`, `DISCONNECTED`, `DEGRADED`).
- **Automatic Reconnection**: Exponential backoff reconnect strategy (1s, 2s, 4s, 8s, 16s) with keepalive ping monitoring.
- **REST Fallback**: If SSE is unavailable or degraded, 15-second background polling activates automatically so RISOLVE remains 100% functional.

---

## 8. Development Demo Simulator Safety Boundaries

- **`app.events.demo_simulator`**: Generates controlled synthetic transactions clearly tagged as `DEMO / SIMULATION MODE`.
- **Baseline Dataset Safety**: Zero mutation of 20,000 baseline historical transactions, zero model retraining, zero historical probability alterations.
- **Task Safety**: Prevents runaway duplicate worker tasks on repeated `/api/demo/start` requests.

---

## 9. Non-Negotiable Financial Safety

RISOLVE is an advisory, human-in-the-loop decision-support system:
- **No Payment Gateway Execution**: Zero payment capturing, chargebacks, or blocking APIs.
- **No Automatic Financial Actions**: Financial decisions remain exclusively human-controlled.
- **Advisory AI**: AI recommendations and reasoning remain advisory only.
