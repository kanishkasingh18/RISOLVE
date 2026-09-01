# RISOLVE — Phase 13: Event-Driven Real-Time Risk Operations Layer Architecture

## 1. Overview
Phase 13 transforms RISOLVE from a polling-based application into a genuinely event-driven, live risk operations platform. When meaningful backend business events occur (such as new transaction detection, ML risk scoring, case status transitions, AI reasoning generation, human decision overrides, and emerging risk pattern alerts), connected frontend clients receive real-time notifications via Server-Sent Events (SSE).

---

## 2. In-Process Event Bus Architecture

```
Application Service (e.g. record_human_decision)
       ↓
Event Envelope (schemas.py)
       ↓
In-Process Event Bus (bus.py — asyncio.Queue)
       ↓
Server-Sent Events Stream Endpoint (GET /api/events/stream)
       ↓
React Event Stream Client (eventStream.js)
       ↓
RealtimeContext (RealtimeContext.jsx)
       ↓
Live UI Updates (Dashboard, Queue, Activity Center, Risk Consoles)
```

### Key Components:
- **`app.events.schemas`**: Strongly-typed `EventEnvelope` model and `EventType` taxonomy.
- **`app.events.bus`**: Thread-safe async singleton managing subscribers with bounded queue buffers to prevent memory leaks and handle slow or disconnected clients gracefully.
- **`app.events.publisher`**: Asynchronous (`publish_event`) and synchronous (`publish_event_sync`) helpers enabling SQLAlchemy services to broadcast events to the event loop.

---

## 3. Server-Sent Events (SSE) Transport

### Endpoint:
`GET /api/events/stream`

### Features:
- **Transport**: `text/event-stream` with `Cache-Control: no-cache` and keep-alive support.
- **Filtering**: Optional `transaction_id` parameter to filter events for a specific case, and `severity` filter.
- **Heartbeat**: Automatic `: ping` comments sent every 15 seconds to prevent connection drops through HTTP proxies.
- **Graceful Disconnect**: Disconnects are caught cleanly without backend exceptions or resource leaks.

---

## 4. Event Envelope Schema

```json
{
  "event_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "event_type": "CASE_STATUS_CHANGED",
  "event_timestamp": "2026-09-01T10:30:00.000Z",
  "transaction_id": "DEMO-RS-004",
  "case_id": 4,
  "actor_type": "SYSTEM",
  "severity": "INFO",
  "payload": {
    "previous_status": "INVESTIGATING",
    "new_status": "REVIEW_READY"
  },
  "correlation_id": "5c9b7d2f-1a3b-4c5d-6e7f-8a9b0c1d2e3f"
}
```

---

## 5. Event Taxonomy

| Event Type | Actor | Description |
|---|---|---|
| `TRANSACTION_RECEIVED` | SYSTEM | New transaction entered the system |
| `RISK_SCORE_GENERATED` | AI | ML Random Forest risk score calculated |
| `INVESTIGATION_STARTED` | SYSTEM | Investigation case initialized |
| `INVESTIGATION_READY` | SYSTEM | Context evidence package prepared |
| `AI_ASSESSMENT_GENERATED` | AI | Context-aware AI reasoning generated |
| `RESOLUTION_PREPARED` | AI | Advisory resolution plan built |
| `CASE_STATUS_CHANGED` | SYSTEM/HUMAN | Lifecycle state transition |
| `HUMAN_DECISION_RECORDED` | HUMAN | Reviewer decision submitted |
| `AI_RECOMMENDATION_OVERRIDDEN` | HUMAN | Human decision counterbalanced AI recommendation |
| `FINAL_OUTCOME_RECORDED` | HUMAN | Post-investigation final ground truth outcome recorded |
| `FEEDBACK_SUBMITTED` | HUMAN | Reviewer utility feedback submitted |
| `COPILOT_QUERY_COMPLETED` | AI | Grounded Copilot Q&A executed |
| `RISK_PATTERN_DETECTED` | SYSTEM | Emerging risk pattern alert detected |
| `SYSTEM_HEALTH_CHANGED` | SYSTEM | SSE connection handshake / connection telemetry |

---

## 6. Audit Trail vs Event Bus Distinction

> [!IMPORTANT]
> - **Audit Trail (`CaseAuditEvent`)**: Permanent, append-only database record stored in SQLite (`case_audit_events` table). Used for compliance, audit logging, and historical playback.
> - **Event Bus (`EventEnvelope`)**: Volatile, high-frequency, in-process stream used exclusively for live client UI updates and real-time operational notifications.

---

## 7. Development Transaction Arrival Simulator

To demonstrate real-time operations without altering historical data:
- **`app.events.demo_simulator`**: Streams controlled synthetic transaction archetypes (`NORMAL_TRANSACTION`, `ELEVATED_RISK_TRANSACTION`, `CONFLICTING_EVIDENCE_TRANSACTION`, `HIGH_VALUE_LEGITIMATE_TRANSACTION`, `VELOCITY_ANOMALY_TRANSACTION`).
- **Control Endpoints**:
  - `GET /api/demo/status`
  - `POST /api/demo/start`
  - `POST /api/demo/pause`
  - `POST /api/demo/stop`
- **Safety Boundary**: Zero baseline dataset mutation. All generated events are clearly labeled as `DEMO / SIMULATION MODE`.

---

## 8. Frontend Real-Time Architecture & REST Fallback

- **`RealtimeProvider`**: Top-level React context maintaining a single shared `EventSource` connection across the application.
- **Connection States**: `CONNECTED`, `CONNECTING`, `RECONNECTING`, `DISCONNECTED`, `DEGRADED`.
- **Automatic Reconnection**: Exponential backoff reconnect strategy (1s, 2s, 4s, 8s, 16s).
- **REST Fallback**: If SSE fails repeatedly, connection degrades to `DEGRADED` and polling fallback engages so RISOLVE remains 100% functional.

---

## 9. Future Production Migration Path

The internal `EventBus` class abstraction decouples business logic from delivery mechanism:
```
Phase 13 (Prototype): In-Process asyncio.Queue
        ↓ (Future Migration)
Production Layer: Redis Pub/Sub / Redis Streams
        ↓ (Scale Out)
Enterprise Operations: Apache Kafka / AWS EventBridge
```
No business services or frontend event handlers will require rewriting during future migration.
