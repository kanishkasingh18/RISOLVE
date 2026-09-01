# RISOLVE — Context-Aware Payment Risk Resolution Agent

## Track
Razorpay AI Builder Internship 2026 — Track 02 (AI Risk Manager)

## Overview
RISOLVE is an AI-assisted payment risk investigation platform that helps merchants understand suspicious transactions by combining machine-learning risk signals, contextual evidence, AI reasoning, resolution guidance, human review, operational intelligence, real-time event streaming, role-based security, and production-grade reliability.

$$\text{DETECT} \rightarrow \text{EXPLAIN} \rightarrow \text{INVESTIGATE} \rightarrow \text{REASON} \rightarrow \text{PRIORITIZE} \rightarrow \text{RESOLVE} \rightarrow \text{HUMAN REVIEW} \rightarrow \text{COPILOT} \rightarrow \text{INTELLIGENCE} \rightarrow \text{SECURITY} \rightarrow \text{PRODUCTION READINESS}$$

---

## Completed Architecture (Phases 1–15)
- **Phase 1 (Synthetic Transaction Dataset)**: 20,000 synthetic transactions, 800 customers, 75 merchants, deterministic demo cases, strict temporal feature generation without temporal leakage.
- **Phase 2 (Risk Detection Engine)**: Random Forest ML model artifact (ROC-AUC 0.992, PR-AUC 0.973, Precision 1.00, Recall 0.94) at threshold 0.4.
- **Phase 3 (Context & Evidence Investigation)**: Deterministic evidence engine generating risk evidence, trust evidence, conflicting signals, and missing information.
- **Phase 4 (AI Risk Reasoning Agent)**: Provider-abstracted AI reasoning agent (Gemini & Mock provider for deterministic offline execution).
- **Phase 5 (Merchant Dashboard)**: React + Vite workbench for merchant risk analysis.
- **Phase 6 (Risk Resolution Assistant)**: Evidence checklist and grounded response draft generator.
- **Phase 7 (Interactive Case Workflow)**: Case lifecycle management (`NEW` $\rightarrow$ `INVESTIGATING` $\rightarrow$ `REVIEW_READY` $\rightarrow$ `REVIEWED`) and persistent review notes.
- **Phase 8 (Case Intelligence Layer)**: Explainable 0–100 Case Priority Score, Attention Explanations, Ranked Evidence by Importance, Missing Evidence Actions, and Historical Similarity Engine.
- **Phase 9 / 10 (Human Decision & Audit Layer)**: Human decision recording with override reasons, final outcome management, append-only audit trail, and reviewer feedback loop.
- **Phase 11 (AI Risk Copilot)**: Conversational, grounded risk investigation assistant answering intent-aware merchant questions with explicit evidence citations, anti-hallucination rules, anti-prompt injection defenses, and zero automatic financial actions.
- **Phase 12 (Risk Intelligence & Pattern Analytics)**: Portfolio-level intelligence layer providing time-series trends (7D, 30D, 90D, All Time), risk vs. trust signal distributions, merchant risk rankings, customer behavioral pattern analytics, and period-over-period emerging risk alerts.
- **Phase 13 (Event-Driven Real-Time Risk Operations Layer)**: Async event bus (`app.events.bus`), Server-Sent Events stream (`GET /api/events/stream`), real-time React context with auto-reconnection & REST fallback, Live Activity Center, toast notifications, controlled transaction simulator, and live KPI refresh.
- **Phase 14 (Security, Auth & API Hardening)**: JWT access tokens, bcrypt password hashing, safe Demo Auth Mode with seeded accounts (`analyst`, `manager`, `admin`, `viewer`), server-side RBAC, authoritative reviewer identity derivation, append-only audit log protection, input validation, CORS restriction, security headers, rate limiting, and authenticated SSE stream.
- **Phase 15 (Production Readiness, Observability, Deployment Hardening & E2E Reliability)**: Systematic audit document ([PHASE_15_AUDIT.md](docs/PHASE_15_AUDIT.md)), complete environment configuration & fail-fast startup validation in `config.py`, structured JSON logging with regex sensitive data redaction filter, UUID4 `X-Request-ID` request correlation middleware, upgraded liveness (`GET /api/health`) and component operational readiness (`GET /api/ready`) probes, UI header System Readiness status indicator and component health modal, end-to-end integration test suite (`test_e2e_journey.py`), 123/123 passing PyTest suite, 0-error frontend build, and 100% untouched ML probability baselines.

See [PRODUCTION_READINESS.md](docs/PRODUCTION_READINESS.md), [PHASE_15_AUDIT.md](docs/PHASE_15_AUDIT.md), [PHASE_15_FINAL_REPORT.md](docs/PHASE_15_FINAL_REPORT.md), [SECURITY.md](docs/SECURITY.md), [REALTIME_ARCHITECTURE.md](docs/REALTIME_ARCHITECTURE.md), and [RISK_INTELLIGENCE.md](docs/RISK_INTELLIGENCE.md) for details.

---

## Security & Access Control

RISOLVE implements prototype-grade RBAC and security hardening:
- **Authentication**: JWT tokens + bcrypt hashed passwords (`RISOLVE_AUTH_SECRET`).
- **Roles**: `READ_ONLY`, `RISK_ANALYST`, `RISK_MANAGER`, `RISK_ADMIN`.
- **Demo Mode**: `RISOLVE_AUTH_MODE=demo` provides 1-click test drive credentials.
- **Reviewer Identity**: Reviewer identity in human decisions and audit trail is derived authoritatively from authenticated tokens.
- **API Hardening**: CORS restriction, security headers, rate limiting, and input validation.

---

## Quick Start

### 1. Run Backend (FastAPI)
```bash
cd backend
pytest backend/tests    # Verify 123 unit, security, & integration tests
uvicorn app.main:app --reload
```

### 2. Run Frontend (React / Vite)
```bash
cd frontend
npm install
npm run dev
```

### 3. Demo Credentials (Demo Auth Mode)
- **Risk Analyst**: `analyst` / `analyst123`
- **Risk Manager**: `manager` / `manager123`
- **Risk Admin**: `admin` / `admin123`
- **Read Only**: `viewer` / `viewer123`
