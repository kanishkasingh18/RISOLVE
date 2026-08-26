# Architecture

This document describes the current and future architecture of RISOLVE.

## Current Architecture (Phase 0)

The system is currently composed of a minimal foundation:

```
Frontend (React + Vite + Tailwind)
       ↓ (REST API)
FastAPI Backend (Python)
       ↓ (SQLAlchemy)
SQLite Database
```

## Future Architecture

The following components will be added in subsequent phases:

* **Risk Engine**: Scikit-learn based machine learning model for initial risk scoring.
* **Context Engine**: Aggregates merchant and customer history.
* **AI Agent**: LLM-powered investigator for analyzing context and generating recommendations.
* **Action Impact Engine**: Evaluates the consequences of Allow/Verify/Block actions.
* **Resolution System**: Manages the workflow of addressing alerts.
* **Audit Trail**: Securely logs all decisions and investigations.
