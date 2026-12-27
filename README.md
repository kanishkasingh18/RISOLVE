# RISOLVE — Context-Aware Payment Risk Resolution Platform

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-RandomForest-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)

**RISOLVE** is an AI-assisted payment risk investigation and human-in-the-loop resolution workbench. It combines machine-learning risk scoring, deterministic risk-versus-trust evidence analysis, AI-generated reasoning, an evidence-grounded Copilot, real-time Server-Sent Events (SSE), and an immutable audit trail to help risk analysts investigate flagged transactions without blindly blocking legitimate customers.

---

## Problem Statement

Traditional payment fraud systems rely heavily on opaque ML probability scores and rigid auto-blocking rules. When a legitimate long-tenure customer makes an unusually large purchase or pays from a new device, automated systems frequently trigger false positives—damaging merchant conversion and customer trust while giving reviewers little context on *why* the payment was flagged.

## Solution & Project Objectives

RISOLVE separates **ML risk detection** from **contextual investigation** and **human decision-making**:
1. **Surface & Contextualize:** Pair ML risk probabilities with side-by-side **Risk Indicators** and **Trust Indicators** so conflicting signals are immediately visible.
2. **Explain & Assist Safely:** Provide structured AI risk reasoning, resolution drafts, and an evidence-grounded Copilot that has **zero** direct SQL access and never executes automated payment blocks or refunds.
3. **Audit & Govern:** Enforce role-based access control (RBAC), require override justifications when human reviewers disagree with AI recommendations, and record every action in an append-only audit ledger.

---

## Key Features

- **Overview Dashboard:** Real-time portfolio KPIs, transaction risk distribution donut chart, activity trend chart, recent transactions table, and live risk alerts.
- **Investigation Workbench:** Searchable, filterable, paginated transaction queue (with `SIM` badges for simulated activity) and a detailed investigation workspace with a semi-circular risk score gauge, Risk vs. Trust evidence cards, Case Intelligence (priority score & similar historical cases), and editable resolution drafts.
- **Human-in-the-Loop Decision & Outcome Workflow:** State-machine-enforced case lifecycle (`NEW` → `INVESTIGATING` → `REVIEW_READY` → `REVIEWED`), confirmation prompts for high-impact decisions (`CONFIRM_RISK` or AI overrides), mandatory override reasons, and final outcome tracking (`VERIFIED_LEGITIMATE`, `CONFIRMED_RISK`, `INSUFFICIENT_EVIDENCE`).
- **AI Risk Copilot:** Intent-aware conversational assistant with anti-hallucination guardrails, prompt-injection resistance, and evidence citations (supports offline `MockProvider` and live `GeminiProvider` via `google-genai`).
- **Real-Time SSE Telemetry & Controlled Simulator:** In-process async event bus streaming live events over `GET /api/events/stream`, paired with an admin-only synthetic transaction simulator.
- **Risk Intelligence & Operations Consoles:** Manager-gated portfolio trend analytics, emerging threat pattern detection, merchant risk clusters, AI-human agreement rates, and override breakdowns.
- **Append-Only Audit Trail:** Chronological case ledger with search filtering and formula-injection-safe CSV export.
- **Security & Observability:** JWT authentication, bcrypt password hashing, server-side RBAC (`READ_ONLY`, `RISK_ANALYST`, `RISK_MANAGER`, `RISK_ADMIN`), rate limiting, security headers, request correlation IDs (`X-Request-ID`), and `/api/health` + `/api/ready` probes.

---

## Complete Investigation Workflow

```text
Dashboard Overview ──▶ Live Transaction Stream (SSE) ──▶ Investigation Workbench
                                                               │
Audit Trail (CSV) ◀── Final Outcome ◀── Human Decision ◀── Evidence & AI Reasoning
```

1. **Monitor:** View portfolio KPIs on **Overview** or receive real-time transaction alerts via the header **Live Risk Activity** drawer.
2. **Triage:** Filter flagged, conflicting, or simulated (`SIM`) transactions in **Investigation Workbench**.
3. **Investigate:** Open a `NEW` transaction and click **Trigger AI Risk Investigation** to run ML scoring, evidence extraction, AI reasoning, Case Intelligence, and resolution planning.
4. **Examine & Consult:** Compare Risk Indicators vs. Trust Indicators and query **RISOLVE Copilot** for grounded explanations.
5. **Decide & Resolve:** Record a human decision (with mandatory override justification if overriding AI) and save the final outcome verdict.
6. **Audit:** Review or export the complete append-only timeline in **Audit Trail**.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, Vite 8, Tailwind CSS 4, Lucide React, Custom SVG Charts |
| **Backend** | Python 3.12, FastAPI 0.110, Uvicorn, Pydantic v2, SQLAlchemy 2.0 |
| **Database** | SQLite (local development / single-node; SQLAlchemy engine guarded for PostgreSQL) |
| **ML & Data** | scikit-learn (`RandomForestClassifier`), pandas, numpy, joblib |
| **AI Providers** | `MockProvider` (deterministic offline), `GeminiProvider` (`google-genai`) |
| **Auth & Security** | PyJWT (HS256), bcrypt, FastAPI `HTTPBearer`, CORS, Security Headers, Rate Limiting |
| **Testing & Lint** | Pytest, FastAPI `TestClient`, Oxlint |

---

## System Architecture

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                        React + Vite Frontend                            │
│  Login │ Overview │ Workbench │ Intelligence │ Copilot │ Audit │ Settings│
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ REST (Bearer JWT) + SSE (?token= on /stream)
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        FastAPI Backend (/api)                           │
│  Auth & RBAC │ Transactions & Cases │ Investigation │ Reasoning & Plan  │
│  Copilot     │ Risk Intelligence    │ Risk Ops      │ Event Bus (SSE)   │
└───────┬──────────────────────────┬──────────────────────────┬───────────┘
        │                          │                          │
        ▼                          ▼                          ▼
┌───────────────┐        ┌──────────────────┐       ┌─────────────────────┐
│  SQLAlchemy   │        │   ML Scorer      │       │    AI Provider      │
│  (SQLite DB)  │        │ (RandomForest)   │       │ (Mock / Gemini SDK) │
└───────────────┘        └──────────────────┘       └─────────────────────┘
```

---

## Project Directory Structure

```text
RISOLVE/
├── backend/
│   ├── app/
│   │   ├── ai/             # AIProvider abstraction (MockProvider, GeminiProvider) & prompts
│   │   ├── api/            # FastAPI routers (transactions, cases, investigations, copilot, etc.)
│   │   ├── auth/           # JWT security, bcrypt hashing, RBAC dependencies, auth router
│   │   ├── core/           # Pydantic Settings validation & structured JSON logging
│   │   ├── database/       # SQLAlchemy engine, session management & init_db()
│   │   ├── events/         # Async EventBus, SSE publisher & DemoSimulator
│   │   ├── ml/             # Trained RandomForest artifact & model_metadata.json
│   │   ├── models/         # ORM models (Transaction, Merchant, Customer, RiskCase, Audit, User)
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   └── services/       # Business logic (scoring, investigation, reasoning, intelligence, ops)
│   ├── tests/              # Automated unit, security, integration & E2E tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # Authenticated fetch client & auth helpers
│   │   ├── components/     # Stitch-designed screens & reusable SVG primitives
│   │   ├── realtime/       # EventSource SSE client & React context
│   │   └── App.jsx / main.jsx
│   └── package.json
├── scripts/                # Synthetic dataset generation, ML training & validation scripts
├── docs/                   # Architecture & phase design documentation
├── .env.example            # Safe environment variable template
├── Dockerfile              # Multi-stage Node + Python container build
└── docker-compose.yml      # Production-safe compose configuration
```

---

## Risk Scoring & AI Functionality

- **ML Risk Detection (`backend/app/services/risk_scoring.py`):** Evaluates 31 pre-transaction behavioral, velocity, device, location, and historical features using a serialized `RandomForestClassifier` (`backend/app/ml/risk_model.joblib`, decision threshold `0.4`). ML probabilities are strictly advisory and are never presented as confirmed fraud.
- **Deterministic Evidence & Case Intelligence (`investigation.py`, `case_intelligence.py`):** Extracts structured `risk_evidence` and `trust_evidence`, flags `conflicting_evidence`, computes an explainable `0–100` Case Priority Score, and surfaces similar historical cases.
- **AI Reasoning, Resolution & Copilot (`ai/provider.py`, `copilot.py`):**
  - `MockProvider` (default `AI_PROVIDER=mock`) provides deterministic offline responses for development and automated testing.
  - `GeminiProvider` (`AI_PROVIDER=gemini`) uses the `google-genai` SDK with `response_schema` structured JSON output when `LLM_API_KEY` is supplied.

---

## Installation & Local Setup

### Prerequisites
- **Python 3.12** (recommended; verified with 3.12.7)
- **Node.js 20+** and **npm**

### 1. Clone & Configure Environment
```bash
git clone https://github.com/kanishkasingh18/RISOLVE.git
cd RISOLVE
cp .env.example .env
```

### 2. Backend Setup & Synthetic Data Generation
```bash
python -m venv backend/.venv
# Windows PowerShell:
.\backend\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source backend/.venv/bin/activate

pip install -r backend/requirements.txt
```
Generate the synthetic dataset and train the local model if `risolve.db` is not yet populated:
```bash
python scripts/generate_data.py
python scripts/train_risk_model.py
```

### 3. Frontend Setup
```bash
cd frontend
npm install
cd ..
```

---

## Environment Variable Configuration

See [`.env.example`](.env.example) for the complete template:

| Variable | Default | Description |
|---|---|---|
| `RISOLVE_ENV` | `development` | `development`, `staging`, or `production` |
| `RISOLVE_AUTH_MODE` | `demo` | `demo` (seeds demo users) or `production` (disables demo seeding) |
| `RISOLVE_AUTH_SECRET` | *(dev default)* | JWT HS256 signing key (**must be >= 32 chars** in production) |
| `RISOLVE_ALLOWED_ORIGINS` | `http://localhost:5173` | Comma-separated CORS origins (wildcard `*` rejected in production) |
| `DATABASE_URL` | `sqlite:///./risolve.db` | SQLAlchemy connection string |
| `AI_PROVIDER` | `mock` | `mock` (offline deterministic) or `gemini` (live `google-genai`) |
| `LLM_API_KEY` | `""` | Gemini API key (required only when `AI_PROVIDER=gemini`) |
| `LLM_MODEL` | `gemini-2.5-flash` | Gemini model identifier |
| `LOG_LEVEL` | `INFO` | Logging granularity |

---

## Startup & Demo Instructions

### Start Backend (Terminal 1, from `RISOLVE/`)
```powershell
$env:RISOLVE_AUTH_MODE = "demo"
$env:AI_PROVIDER = "mock"
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

### Start Frontend (Terminal 2, from `RISOLVE/frontend/`)
```bash
npm run dev
```
Open **`http://localhost:5173`** in your browser. *(Vite proxies `/api` to `http://127.0.0.1:8000`.)*

### Demo Workflow
1. On the **Login** screen, select a seeded demo role (`admin`, `manager`, `analyst`, or `viewer` — see `backend/app/auth/service.py` for local demo passwords) and sign in.
2. Explore **Overview**, then navigate to **Settings** and click **Start Simulator** to stream synthetic `SIM-TX-*` transactions into the live queue.
3. Open **Investigation Workbench**, select any `NEW` transaction or `DEMO-RS-004` (Hero Case), run **Trigger AI Risk Investigation**, query **RISOLVE Copilot**, record a **Human Decision** and **Final Outcome**, and inspect **Audit Trail**.

---

## API Documentation

When `RISOLVE_AUTH_MODE=demo`, interactive OpenAPI docs are available at `http://127.0.0.1:8000/docs`.

| Group | Key Endpoints |
|---|---|
| **Auth** | `POST /api/auth/login`, `GET /api/auth/me`, `GET /api/auth/users` |
| **Health** | `GET /api/health`, `GET /api/ready` |
| **Transactions & Cases** | `GET /api/transactions`, `GET /api/transactions/overview-metrics`, `GET /api/cases/{tx_id}`, `POST /api/cases/{tx_id}/investigate` |
| **Investigation & AI** | `GET /api/investigations/{tx_id}`, `GET /api/reasoning/{tx_id}`, `GET /api/resolution/{tx_id}`, `GET /api/case-intelligence/{tx_id}`, `POST /api/copilot/{tx_id}/ask` |
| **Decisions & Audit** | `POST /api/cases/{tx_id}/decision`, `POST /api/cases/{tx_id}/outcome`, `POST /api/cases/{tx_id}/feedback`, `GET /api/cases/{tx_id}/audit` |
| **Intelligence & Ops** | `GET /api/risk-operations/analytics`, `GET /api/risk-intelligence/{overview,trends,signals,merchants,customers,ai-vs-human,emerging-patterns}` |
| **Realtime & Demo** | `GET /api/events/stream`, `GET /api/demo/status`, `POST /api/demo/{start,pause,stop}` |

---

## Testing Instructions

Run backend tests against an isolated SQLite database copy:
```powershell
Copy-Item .\risolve.db .\test_risolve.db -Force
$env:DATABASE_URL = "sqlite:///./test_risolve.db"
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v --tb=short
```

Run frontend lint and production build:
```bash
cd frontend
npm run lint
npm run build
```

---

## Security Considerations

- **Fail-Fast Production Validation:** `Settings.validate_configuration()` blocks startup if `RISOLVE_ENV=production` is paired with `RISOLVE_AUTH_MODE=demo`, a default/short `RISOLVE_AUTH_SECRET`, or wildcard `RISOLVE_ALLOWED_ORIGINS=*`.
- **RBAC & Authoritative Identity:** Human decisions and audit `actor_id` are derived server-side from the authenticated JWT (`READ_ONLY < RISK_ANALYST < RISK_MANAGER < RISK_ADMIN`).
- **Token Scoping:** REST endpoints require `Authorization: Bearer <token>`; query-string `?token=` authentication is restricted strictly to the SSE endpoint (`GET /api/events/stream`) required by browser `EventSource`.
- **Input & Export Safety:** CSV exports sanitize formula-injection prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`); log filters redact sensitive JSON keys and query-string tokens; 500 error handlers suppress internal stack traces.

---

## Current Limitations & Future Improvements

- **Limitations:**
  - Browser `EventSource` passes the JWT as a query parameter on `/api/events/stream?token=...`; for hardened edge-proxy deployments, replace with short-lived single-use SSE tickets or `HttpOnly` cookies.
  - Rate limiting and the SSE `EventBus` are process-local (in-memory), requiring Redis for multi-worker horizontal scaling.
  - Self-service user registration and password reset flows are not implemented.
  - Live `GeminiProvider` requires a valid `LLM_API_KEY`; local verification used `MockProvider` and unit-tested SDK mocks.
- **Future Improvements:**
  - Move JWT storage from `localStorage` to `HttpOnly`, `Secure`, `SameSite` cookies.
  - Add Alembic migrations and PostgreSQL integration tests in CI.
  - Connect Redis Pub/Sub for multi-replica SSE broadcasting.

---

## Deployment Instructions

### Docker (Containerized)
`Dockerfile` builds the React frontend (`npm run build`) and serves it alongside FastAPI on port `8000`. Note: `docker build` was not executed in the local audit environment because Docker was not installed.
```bash
export RISOLVE_AUTH_SECRET="your-32-plus-character-random-secret"
export RISOLVE_ALLOWED_ORIGINS="https://your-domain.com"
docker compose up --build
```

### Free Public Portfolio Deployment (Render + Vercel)

RISOLVE includes [`render.yaml`](render.yaml) and [`frontend/vercel.json`](frontend/vercel.json) for zero-cost portfolio hosting:

#### 1. Backend on Render (Free Web Service)
- **Repository:** `https://github.com/kanishkasingh18/RISOLVE`
- **Root Directory:** *(leave blank / repo root)*
- **Runtime:** Python 3 (`PYTHON_VERSION=3.12.7`)
- **Build Command:** `pip install -r backend/requirements.txt`
- **Start Command:** `uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/api/health`
- **Environment Variables:**
  - `RISOLVE_ENV=production`
  - `RISOLVE_AUTH_MODE=public_demo` *(seeds `analyst`, `manager`, and `viewer` only; disables `admin` login so public visitors cannot trigger admin simulator controls)*
  - `RISOLVE_AUTO_SEED_DEMO=true` *(auto-generates 60 synthetic transactions + `DEMO-RS-001..005` on first boot when SQLite is missing)*
  - `AI_PROVIDER=mock`
  - `DATABASE_URL=sqlite:///./risolve_demo.db`
  - `RISOLVE_AUTH_SECRET=<generate 32+ character random secret>`
  - `RISOLVE_ALLOWED_ORIGINS=https://your-vercel-app.vercel.app` *(exact Vercel origin, no trailing slash)*

#### 2. Frontend on Vercel (Free Hobby Tier)
- **Root Directory:** `frontend`
- **Framework Preset:** `Vite`
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **Environment Variables:**
  - `VITE_API_BASE=https://your-render-service.onrender.com/api`

> **Note:** On Render's free tier, the SQLite file is ephemeral and resets when the service spins down or redeploys; `RISOLVE_AUTO_SEED_DEMO=true` automatically re-populates synthetic demo data on startup. PostgreSQL runtime compatibility is currently **unverified** (`psycopg2-binary` is not in `requirements.txt`, and `scripts/train_risk_model.py` / `scripts/update_db.py` use `sqlite3` directly).

---

## Screenshots

*Interactive browser screenshots were not captured during the automated audit because Chrome remote debugging (`DevToolsActivePort`) was unavailable in the local environment. After starting the app locally, you can view all screens at `http://localhost:5173`.*

---

## Author

**Kanishka Singh**  
- GitHub: [https://github.com/kanishkasingh18/RISOLVE](https://github.com/kanishkasingh18/RISOLVE)
