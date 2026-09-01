# RISOLVE Phase 15 — System Audit Document

**Date**: September 1, 2026  
**Target Repository**: `F:/RISOLVE`  
**Scope**: Production Readiness, Observability, Deployment Hardening & End-to-End Reliability  

---

## 1. Current System Architecture

RISOLVE is a context-aware payment risk resolution agent designed as an advisory, human-in-the-loop risk operations platform. The platform is structured around a 14-phase architecture:

```
Transaction Event
  ├── Phase 2 ML Risk Detection (Random Forest, ROC-AUC 0.992)
  ├── Phase 3 Evidence Engine (Context, Trust, Risk, Conflicting Signals)
  ├── Phase 4 AI Risk Reasoning Agent (Gemini / Mock Provider)
  ├── Phase 5 Merchant Investigation Workbench (React + Vite + TailwindCSS)
  ├── Phase 6 Risk Resolution Assistant (Checklists & Draft Responses)
  ├── Phase 7 Interactive Case Lifecycle Workflow (NEW -> INVESTIGATING -> REVIEW_READY -> REVIEWED)
  ├── Phase 8 Case Intelligence Layer (0-100 Priority Score, Historical Similarity)
  ├── Phase 9/10 Human Decision, Outcome Verdict, Feedback & Append-Only Audit Trail
  ├── Phase 11 AI Risk Copilot (Grounded Q&A, Anti-Hallucination & Anti-Prompt Injection)
  ├── Phase 12 Portfolio Risk Intelligence Analytics (Read-Only Trends, Risk vs Trust Distributions)
  ├── Phase 13 Real-Time Risk Operations (Async Event Bus, SSE Stream, Transaction Simulator)
  └── Phase 14 Security, Auth & RBAC (JWT, Bcrypt, 4 User Roles, Authoritative Reviewer Identity)
```

---

## 2. Runtime Dependencies

### Backend Dependencies (`backend/requirements.txt`)
- **Core Web Framework**: `fastapi==0.115.0`, `uvicorn==0.30.6`
- **Database ORM**: `sqlalchemy==2.0.35`
- **Machine Learning & Math**: `scikit-learn==1.5.2`, `joblib==1.4.2`, `numpy==2.1.1`, `pandas==2.2.2`
- **Authentication & Security**: `pyjwt==2.13.0`, `passlib==1.7.4`, `bcrypt==5.0.0`
- **Configuration & Validation**: `pydantic==2.13.0`, `pydantic-settings==2.5.2`, `python-dotenv==1.0.1`
- **AI Integrations**: `google-genai==0.1.1`
- **Testing Infrastructure**: `pytest==8.1.1`, `httpx==0.27.2`

### Frontend Dependencies (`frontend/package.json`)
- **Core Framework**: `react==19.0.0`, `react-dom==19.0.0`
- **Build Tooling & Bundler**: `vite==8.2.2`, `@vitejs/plugin-react==4.3.1`
- **UI Components & Icons**: `lucide-react==0.446.0`
- **Styling**: `tailwindcss==4.0.0`, `@tailwindcss/vite==4.0.0`

---

## 3. Environment Variables Audit

The platform currently evaluates the following environment configuration parameters:

| Variable Name | Required / Optional | Default (Demo) Value | Production Purpose |
| :--- | :---: | :--- | :--- |
| `DATABASE_URL` | Optional | `sqlite:///./risolve.db` | Connection string for persistent database |
| `RISOLVE_ENV` | Optional | `development` | Operating environment (`development`, `staging`, `production`) |
| `RISOLVE_AUTH_MODE` | Optional | `demo` | Auth provisioning mode (`demo`, `production`) |
| `RISOLVE_AUTH_SECRET` | Optional | `risolve-dev-secret-key...` | JWT HMAC-SHA256 signing secret key |
| `RISOLVE_ACCESS_TOKEN_EXPIRE_MINUTES` | Optional | `60` | JWT token validity window in minutes |
| `RISOLVE_ALLOWED_ORIGINS` | Optional | `http://localhost:5173` | Comma-separated list of authorized CORS origins |
| `AI_PROVIDER` | Optional | `mock` | Reasoning provider (`mock`, `gemini`) |
| `LLM_API_KEY` / `GEMINI_API_KEY` | Conditional | `None` | API key required when `AI_PROVIDER=gemini` |
| `LLM_MODEL` | Optional | `gemini-2.5-flash` | Target LLM model name |
| `LOG_LEVEL` | Optional | `INFO` | Logging granularity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |

---

## 4. Startup & Database Initialization Requirements

1. **Database Auto-Migration**: `init_db()` in [session.py](file:///f:/RISOLVE/backend/app/database/session.py) executes `Base.metadata.create_all(bind=engine)` and performs non-destructive column inspection on `risk_cases`.
2. **Demo User Seeding**: In `RISOLVE_AUTH_MODE=demo`, `seed_demo_users(db)` seeds 4 default user accounts (`analyst`, `manager`, `admin`, `viewer`) with hashed passwords if they do not exist.
3. **ML Model Preloading**: `risk_scoring_service` loads `backend/app/ml/risk_model.joblib` into memory at process start.
4. **Simulator Cleanup**: FastAPI `@app.on_event("shutdown")` gracefully terminates any active `demo_simulator` loops.

---

## 5. Frontend & Backend Interdependency

- **REST API Base URL**: All requests route through relative `/api/*` endpoints via Vite dev proxy (`/api` $\rightarrow$ `http://localhost:8000`).
- **Authorization Flow**: Requests pass `Authorization: Bearer <token>` attached by `authenticatedFetch()` in `frontend/src/api/api.js`.
- **Real-Time Telemetry**: Browser connects to `/api/events/stream?token=<token>` via HTML5 `EventSource`. Auto-reconnects with exponential backoff on drop.

---

## 6. Audit Findings & Technical Debt Identification

### A. Failure Points & Missing Production Safeguards
1. **Weak Startup Configuration Validation**: If `RISOLVE_ENV=production`, the application does not currently block startup if `RISOLVE_AUTH_SECRET` is left as default or missing.
2. **Unstructured Debug Logging**: Unstructured `print()` statements are scattered across backend services instead of a centralized, JSON/structured logger.
3. **Missing Correlation IDs**: API calls lack a unified `X-Request-ID` correlation header to trace cross-service execution logs.

### B. Missing Observability & System Readiness
1. **Basic Liveness Only**: `GET /api/health` currently returns a static status string without assessing component readiness (Database connectivity, ML model integrity, AI Provider availability, Realtime Bus state).
2. **No UI System Status Indicator**: The frontend dashboard lacks a visual indicator of component health states (`HEALTHY`, `DEGRADED`, `OFFLINE`).

### C. Real-Time SSE Hardening
1. **Volatile In-Process Buffer**: SSE events delivered over HTTP streams are volatile. The system must clearly distinguish between real-time transient notifications and authoritative persistent database audit records.

### D. Frontend Resilience & UX Polish
1. **401 Session Expiration UX**: When a JWT token expires, 401 API responses need a unified mechanism to auto-clear `localStorage` credentials and display a clean "Session Expired" notification.
2. **Role Restrictions Clarity**: Ensure buttons and controls for restricted roles display explicit explanatory banners (e.g., `READ_ONLY` role guidance).

---

## 7. Action Plan for Phase 15

1. Implement startup configuration validation in `backend/app/core/config.py`.
2. Implement structured logger in `backend/app/core/logging.py`.
3. Implement Request Correlation ID Middleware in `backend/app/main.py`.
4. Implement `/api/ready` operational readiness endpoint in `backend/app/api/health.py`.
5. Add a compact System Health Status Indicator in the UI header (`Dashboard.jsx`).
6. Harden frontend 401 session expiration handling (`auth.js` / `api.js`).
7. Create comprehensive end-to-end integration test suite (`backend/tests/test_e2e_journey.py`).
8. Create `docs/PRODUCTION_READINESS.md` and `docs/PHASE_15_FINAL_REPORT.md`.
