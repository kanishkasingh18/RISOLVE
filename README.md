# RISOLVE — Context-Aware Payment Risk Resolution Agent

## Track
Razorpay AI Builder Internship 2026
Track 02 — AI Risk Manager

## Problem
A risk alert tells a merchant that a transaction may be suspicious, but does not necessarily tell them why it is risky, what evidence supports or contradicts the decision, or what action they should take next.

## Planned Solution
RISOLVE will bridge the gap between risk detection and risk resolution by combining:
* risk signals
* merchant context
* customer history
* trust/counter-evidence
* AI investigation
* action-impact analysis
* explainable recommendations
* audit trails

## Current Status
**Phase 0 — Project Foundation**

## Planned Architecture
React → FastAPI → SQLite

*(with future ML and AI components)*

## Local Setup

### 1. Install Dependencies & Run Frontend
```bash
cd frontend
npm install
npm run dev
```

### 2. Install Dependencies & Run Backend
```bash
cd backend
python -m venv venv

# Windows:
.\venv\Scripts\activate
# Mac/Linux:
# source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 3. Initialize Database
*(Database initialization will be handled via Alembic or direct SQLAlchemy create_all commands in future phases. Currently, the database connection is configured but schema is not applied.)*
