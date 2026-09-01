# RISOLVE — Final Hackathon & Production Submission

## Project Summary

- **PROJECT NAME**: RISOLVE — Context-Aware Payment Risk Resolution Agent
- **TRACK**: Razorpay AI Builder Internship 2026 — Track 02 (AI Risk Manager)
- **ONE-LINE DESCRIPTION**: An advisory, human-in-the-loop payment risk operations platform combining ML detection, contextual evidence reasoning, AI copilot guidance, real-time event telemetry, and production-grade observability.
- **PROBLEM**: Payment fraud detection systems generate high volumes of alerts with high false-positive rates, overwhelming risk ops teams with opaque ML scores that lack contextual evidence, clear explanation, or structured resolution guidance.
- **SOLUTION**: RISOLVE turns raw transaction alerts into context-aware risk cases. It balances risk indicators against trust signals, generates grounded AI reasoning, suggests resolution checklists, enforces authoritative human review with override audit trails, and provides real-time portfolio risk intelligence.
- **CORE DIFFERENTIATOR**: Advisory, Human-in-the-Loop Architecture with Zero Autonomous Financial Actions. High ML risk scores are transparently counterbalanced against customer tenure and historical trust evidence, allowing human analysts to safely override false positives with mandatory justification.

---

## Technical Stack & Infrastructure

- **Backend**: FastAPI 0.110.0, Python 3.13, SQLAlchemy 2.0.35, SQLite3, Uvicorn 0.29.0
- **Frontend**: React 19.0.0, Vite 8.2.2, TailwindCSS 4.0.0, Lucide React 0.446.0
- **Machine Learning**: Scikit-Learn 1.7.2 (RandomForestClassifier, ROC-AUC 0.992, PR-AUC 0.973, MD5 `a2db9b72988612d5e177a777c2aa4f35`)
- **AI Provider Layer**: Abstracted AI Provider (Google Gemini 2.5 Flash / Mock Provider for 100% offline deterministic execution)
- **Real-Time Telemetry**: HTML5 EventSource Server-Sent Events (SSE) stream (`/api/events/stream`) with automatic reconnection and REST fallback
- **Security & RBAC**: JWT Bearer Tokens, Bcrypt password hashing, 4 User Roles (`RISK_ANALYST`, `RISK_MANAGER`, `RISK_ADMIN`, `READ_ONLY`), Request Correlation (`X-Request-ID`), Regex Log Redaction, Rate Limiting, and CORS controls

---

## Submission Artifacts & Verification

- **GITHUB REPOSITORY**: `F:/RISOLVE` (Prepped for remote release)
- **CONTAINER & DEPLOYMENT**: `Dockerfile` & `docker-compose.yml` (Single-port Uvicorn + Vite dist SPA mount)
- **HERO DEMO CASE**: `DEMO-RS-004` (Conflicting Evidence Hero Case — 78% ML risk score counterbalanced by 300+ days customer trust tenure)

### Demo Credentials (Demo Auth Mode):
- **Risk Analyst**: `analyst` / `analyst123`
- **Risk Manager**: `manager` / `manager123`
- **Risk Admin**: `admin` / `admin123`
- **Read Only**: `viewer` / `viewer123`

---

## Empirical Test & Validation Results

| Test Category | Command | Measured Result | Status |
| :--- | :--- | :--- | :---: |
| **Backend Test Suite** | `python -m pytest backend/tests` | **123 / 123 tests passed** (41.21s) | **PASSED** |
| **Data Integrity Check** | `python scripts/validate_data.py` | **100 / 100 transactions passed** (0 leakage) | **PASSED** |
| **Frontend Linter** | `npm --prefix frontend run lint` | **0 errors, 8 warnings** across 21 files | **PASSED** |
| **Frontend Production Build**| `npm --prefix frontend run build` | **Vite build completed cleanly in 14.53s** | **PASSED** |
| **ML Model Hash** | MD5 of `risk_model.joblib` | `a2db9b72988612d5e177a777c2aa4f35` | **UNTOUCHED** |
| **Hero Predictions** | `DEMO-RS-001` through `005` | `0.21, 0.97, 0.00, 0.78, 1.00` | **UNTOUCHED** |

---

## Safety Boundaries & Financial Safety Assertions

1. **Zero Financial Execution**: The codebase contains NO functions or integrations for executing payments, issuing refunds, blocking credit cards, or initiating chargebacks.
2. **Authoritative Human Decision**: AI suggestions are advisory-only. Only authenticated human reviewers (`RISK_ANALYST` or higher) can record decisions.
3. **Immutable ML Baseline**: Model weights, predictions, and synthetic labels are 100% frozen.
4. **Append-Only Audit Log**: Review decisions, override reasons, and final outcomes are permanently logged to `case_audit_events` and cannot be modified or deleted via API.
