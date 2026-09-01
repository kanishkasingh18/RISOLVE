# RISOLVE Security, Authentication, Authorization & API Hardening

This document outlines the security architecture, authentication mechanisms, server-side authorization controls, audit integrity guarantees, and API hardening implemented in **Phase 14** of the RISOLVE platform.

---

## 1. Authentication Architecture

RISOLVE implements a secure, stateless token-based authentication mechanism designed specifically for FastAPI and risk operation web applications.

- **Tokens**: JSON Web Tokens (JWT) signed with HMAC SHA-256 (`HS256`).
- **Secret Management**: Signing keys are loaded dynamically via the `RISOLVE_AUTH_SECRET` environment variable.
- **Password Storage**: User passwords are never stored in plaintext. All credentials are hashed using standard `bcrypt` with unique salts.
- **Token Lifespan**: Configurable via `RISOLVE_ACCESS_TOKEN_EXPIRE_MINUTES` (default: 60 minutes).

### Key Files:
- `backend/app/auth/security.py`: Password hashing and JWT generation/decoding.
- `backend/app/auth/dependencies.py`: Token extraction from `Authorization: Bearer <token>` headers or `token` query parameters (used for SSE EventSource compatibility).
- `backend/app/auth/router.py`: API routes `/api/auth/login`, `/api/auth/me`, `/api/auth/users`.

---

## 2. Development / Demo Authentication Mode

To support interactive demonstrations and local developer workflows without exposing production secrets, RISOLVE provides a safe **Demo Auth Mode**.

- **Environment Setting**: `RISOLVE_AUTH_MODE=demo` (default)
- **Automatic Seeding**: Upon database initialization in demo mode, four pre-configured demo user accounts are created with hashed passwords:

| Username | Default Password | Role | Description |
| :--- | :--- | :--- | :--- |
| `analyst` | `analyst123` | `RISK_ANALYST` | Case investigation, decision submission, final outcomes, feedback |
| `manager` | `manager123` | `RISK_MANAGER` | Analytics, performance metrics, Risk Intelligence access |
| `admin` | `admin123` | `RISK_ADMIN` | Full administrative control + Live Demo Simulator controls |
| `viewer` | `viewer123` | `READ_ONLY` | Read-only inspection of cases, evidence, reasoning, and Copilot |

*Note: In production environments (`RISOLVE_AUTH_MODE=production`), demo account auto-seeding is disabled and real enterprise identity provisioning is required.*

---

## 3. Role-Based Access Control (RBAC)

Authorization is strictly enforced on the **BACKEND** via FastAPI dependencies (`require_role(...)`). Hiding UI buttons is treated purely as user experience polish, never as a security boundary.

### Role Hierarchy & Permissions Matrix

```
READ_ONLY (Rank 1)
  ├── RISK_ANALYST (Rank 2)
  │     ├── RISK_MANAGER (Rank 3)
  │     │     └── RISK_ADMIN (Rank 4)
```

| Endpoint Path | Method | Minimum Role Required | Functionality |
| :--- | :---: | :--- | :--- |
| `/api/health` | GET | `PUBLIC` | System operational health status |
| `/api/auth/login` | POST | `PUBLIC` | User authentication & JWT issuance |
| `/api/auth/me` | GET | `AUTHENTICATED` | Retrieve current user profile |
| `/api/transactions` | GET | `READ_ONLY` | View transaction queue |
| `/api/investigations/{id}` | GET | `READ_ONLY` | View evidence investigation |
| `/api/reasoning/{id}` | GET | `READ_ONLY` | View AI risk reasoning |
| `/api/resolution/{id}` | GET | `READ_ONLY` | View resolution plan |
| `/api/cases/{id}` | GET | `READ_ONLY` | View case status |
| `/api/cases/{id}/audit` | GET | `READ_ONLY` | View append-only audit trail |
| `/api/copilot/{id}/ask` | POST | `READ_ONLY` | Natural language case Q&A |
| `/api/events/stream` | GET | `READ_ONLY` | Authenticated SSE telemetry stream |
| `/api/cases/{id}/investigate` | POST | `RISK_ANALYST` | Start case investigation |
| `/api/cases/{id}/review` | POST | `RISK_ANALYST` | Mark case reviewed |
| `/api/cases/{id}/decision` | POST | `RISK_ANALYST` | Record human decision |
| `/api/cases/{id}/outcome` | POST | `RISK_ANALYST` | Record final outcome verdict |
| `/api/cases/{id}/feedback` | POST | `RISK_ANALYST` | Record reviewer feedback |
| `/api/risk-operations/analytics` | GET | `RISK_MANAGER` | Operational metrics & analytics |
| `/api/risk-intelligence/*` | GET | `RISK_MANAGER` | Portfolio risk intelligence |
| `/api/demo/*` | POST | `RISK_ADMIN` | Start/Pause/Stop transaction simulator |
| `/api/auth/users` | GET | `RISK_ADMIN` | List registered system users |

---

## 4. Reviewer Identity & Audit Integrity

- **Authoritative Server-Side Identity**: `reviewer_id` and `actor_id` values attached to human decisions and audit logs are derived directly from the authenticated JWT token (`current_user.username`). Client-supplied `reviewer_id` fields in request bodies are ignored. User impersonation is impossible.
- **Append-Only Audit Guarantee**: The `case_audit_events` database log maintains an append-only guarantee. No HTTP endpoints exist for deleting, editing, or truncating audit history.

---

## 5. Network & API Hardening

### CORS Hardening
- Wildcard CORS (`allow_origins=["*"]`) with credentials is strictly disabled.
- Allowed origins are explicitly loaded from `RISOLVE_ALLOWED_ORIGINS` (default: `http://localhost:5173`).

### Security Headers Middleware
All HTTP responses include security headers:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `X-XSS-Protection: 1; mode=block`

### Rate Limiting & Abuse Protection
An in-memory sliding-window rate limiter protects sensitive endpoints against brute force and abuse:
- `/api/auth/login`: Max 10 requests / 60 seconds per IP.
- `/api/copilot`: Max 30 requests / 60 seconds per IP.
- `/api/demo`: Max 20 requests / 60 seconds per IP.

### Input Validation
Pydantic schemas strictly validate string input lengths and enumerations across all request payloads (`question` <= 1000 chars, `reviewer_note` <= 2000 chars, `override_reason` <= 500 chars).

### Safe Error Handling
Backend exception handlers sanitize error responses. Internal stack traces, database file paths, or sensitive internal symbols are never leaked to external clients.

---

## 6. SSE Stream Authentication

Browser `EventSource` APIs do not support setting custom `Authorization` HTTP headers out-of-the-box. RISOLVE implements dual token extraction in `get_current_user`:
1. Check `Authorization: Bearer <token>` header first.
2. If missing, check URL query parameter `?token=<token>`.

The frontend EventStream client automatically attaches the active session token upon connection: `/api/events/stream?token=<JWT_TOKEN>`.

---

## 7. Production Migration Requirements

Before deploying RISOLVE to external or production environments, the following steps must be completed:
1. Set `RISOLVE_AUTH_MODE=production`.
2. Generate and set a high-entropy secret key for `RISOLVE_AUTH_SECRET`.
3. Configure enterprise single sign-on (SSO) / OAuth2 / OIDC connector if required.
4. Restrict `RISOLVE_ALLOWED_ORIGINS` to authorized frontend domain names.
5. Place FastAPI behind a reverse proxy (e.g. Nginx / AWS ALB) enforcing HTTPS / TLS.
