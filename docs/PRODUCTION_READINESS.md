# RISOLVE — Production Readiness & Operations Guide

## Overview

This guide outlines startup validation rules, configuration parameters, structured logging, observability endpoints, security hardening, and operational runbooks for deploying RISOLVE to production environments.

---

## 1. Environment Configuration & Validation

RISOLVE employs central configuration validation defined in `backend/app/core/config.py`. When launched with `RISOLVE_ENV=production`, the application executes fail-fast validation upon startup.

### Environment Variable Matrix

| Variable | Required in Production | Default Value | Description |
| :--- | :--- | :--- | :--- |
| `RISOLVE_ENV` | Yes | `development` | Environment mode (`development`, `production`, `testing`). |
| `RISOLVE_AUTH_MODE` | Yes | `jwt` | Authentication mode (`jwt` or `demo`). Must be `jwt` in production. |
| `RISOLVE_AUTH_SECRET` | Yes | *Must be set* | Cryptographic secret for signing JWT tokens (min 32 chars). |
| `RISOLVE_ALLOWED_ORIGINS` | Yes | `http://localhost:5173...` | Comma-separated list of allowed CORS origins. |
| `LOG_LEVEL` | No | `INFO` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `AI_PROVIDER` | No | `mock` | AI Provider selection (`mock`, `gemini`, `openai`). |
| `LLM_API_KEY` | If provider is LLM | `""` | API key for external LLM calls. |
| `DATABASE_URL` | No | `sqlite:///./risolve.db` | SQLAlchemy database connection URI. |

### Fail-Fast Startup Validation
If `RISOLVE_ENV=production` is detected:
1. `RISOLVE_AUTH_SECRET` must NOT equal `"change_this_secret_in_production_environment_32_chars"` or be under 32 characters.
2. `RISOLVE_AUTH_MODE` must NOT equal `"demo"`.
3. If validation fails, `ValueError` is raised and the process terminates immediately before accepting traffic.

---

## 2. Structured Logging & Redaction

All backend logs are formatted via `backend/app/core/logging.py`.

### Log Structure
Logs emit JSON/Structured key-value pairs including:
- `timestamp`: ISO 8601 UTC timestamp
- `level`: Log level (`INFO`, `WARN`, `ERROR`)
- `logger`: Subsystem logger name (`risolve`, `uvicorn`, `httpx`)
- `request_id`: Request Correlation ID (`X-Request-ID` UUID4)
- `transaction_id`: Target risk case/transaction context
- `user_id`: Authenticated user identity
- `operation`: Endpoint or background routine executed
- `duration_ms`: Execution latency in milliseconds

### Sensitive Data Redaction
The custom `SensitiveDataRedactor` filter automatically strips sensitive tokens from all log payloads using regex patterns:
- Passwords (`"password": "..."`)
- Authorization headers (`Bearer eyJ...`)
- Cryptographic secret keys (`RISOLVE_AUTH_SECRET`)
- API keys (`LLM_API_KEY=...`)

---

## 3. Observability & Health Monitoring

RISOLVE provides separated Liveness and Readiness probes conforming to Kubernetes and cloud container standards.

### Liveness Probe (`GET /api/health`)
- **Purpose**: Fast process health check answering "Is FastAPI responding?"
- **Response HTTP Status**: `200 OK`
- **Payload**:
```json
{
  "status": "healthy",
  "service": "risolve-api",
  "version": "1.0.0",
  "environment": "production",
  "auth_mode": "jwt",
  "timestamp": "2026-09-01T16:20:00.000Z"
}
```

### Readiness Probe (`GET /api/ready` or `GET /api/readiness`)
- **Purpose**: Component dependency verification answering "Can RISOLVE handle risk operations?"
- **Response HTTP Status**: `200 OK` (or `503 Service Unavailable` if unhealthy)
- **Sub-System Checks**:
  1. **Database**: Executes `SELECT 1` query to verify DB connection.
  2. **Schema Tables**: Verifies presence of `transactions`, `merchants`, `customers`, `risk_cases`, and `case_audit_events`.
  3. **ML Engine**: Verifies `risk_model.joblib` artifact is loaded in memory and classifier is ready.
  4. **AI Provider**: Validates active provider instance (`MockProvider`, `GeminiProvider`, or `OpenAIProvider`).
  5. **Realtime Event Bus**: Verifies SSE pub-sub event bus is active.

- **Payload**:
```json
{
  "status": "ready",
  "environment": "production",
  "auth_mode": "jwt",
  "timestamp": "2026-09-01T16:20:00.000Z",
  "components": {
    "database": { "status": "connected", "type": "SQLite" },
    "tables": { "status": "all_present", "count": 5 },
    "ml_engine": { "status": "ready", "model_type": "RandomForestClassifier", "threshold": 0.4 },
    "ai_provider": { "status": "available", "provider_type": "Mock", "configured_mode": "mock" },
    "realtime_bus": { "status": "ready", "subscriber_count": 2 }
  }
}
```

### UI Operational Readiness Indicator
The React header displays a live `SYSTEM: READY` status pill. Clicking the pill opens an interactive **System Operational Readiness** modal rendering real-time health telemetry across all sub-systems.

---

## 4. End-to-End Test Suite

Run the full automated test suite containing 123 integration and unit tests:

```bash
# Execute PyTest suite
pytest backend/tests

# Validate Synthetic Data & Temporal Integrity
python scripts/validate_data.py

# Execute Frontend Linter
npm --prefix frontend run lint

# Build Frontend Bundle
npm --prefix frontend run build
```

---

## 5. Production Deployment Checklist

1. [x] Set `RISOLVE_ENV=production` in production host environment.
2. [x] Set `RISOLVE_AUTH_MODE=jwt`.
3. [x] Generate strong 64-char `RISOLVE_AUTH_SECRET`.
4. [x] Configure `RISOLVE_ALLOWED_ORIGINS` to exact domain names.
5. [x] Verify ML model artifact MD5 hash matches `a2db9b72988612d5e177a777c2aa4f35`.
6. [x] Confirm `GET /api/ready` returns `"status": "ready"`.
7. [x] Verify hero case predictions (`DEMO-RS-001` through `005`) remain identical to baseline.
