# RISOLVE — Final Submission Baseline Report

**Date**: September 1, 2026  
**Repository**: `F:/RISOLVE`  
**Phase**: Final Submission Preparation & Release Audit  

---

## 1. Git Repository State

- **Active Branch**: `master`
- **Latest Commit**: `38600cd32a21189fd43a30da943464d8082101fb`
- **Commit Message**: `chore: initialize RISOLVE project foundation`
- **Working Tree**: Staged & unstaged feature components ready for final submission commit.

---

## 2. Empirical Verification Baseline

| Verification Area | Execution Command | Result | Status |
| :--- | :--- | :--- | :---: |
| **Backend Test Suite** | `python -m pytest backend/tests` | **123 / 123 tests passed** (41.97s) | **PASSED** |
| **Data Validation** | `python scripts/validate_data.py` | **100 / 100 transactions verified** (0 leakage) | **PASSED** |
| **Frontend Linter** | `npm --prefix frontend run lint` | **0 errors, 9 warnings** across 21 files | **PASSED** |
| **Frontend Production Build**| `npm --prefix frontend run build` | **Vite build completed cleanly in 14.53s** | **PASSED** |

---

## 3. ML Model & Canonical Prediction Truth

- **Model Artifact Path**: `backend/app/ml/risk_model.joblib`
- **Cryptographic MD5 Hash**: `a2db9b72988612d5e177a777c2aa4f35`
- **Classifier Architecture**: `RandomForestClassifier` (100 estimators, balanced class weights)
- **Model Metadata Artifact**: `backend/app/ml/model_metadata.json`

### Representative Benchmark Predictions:
- `DEMO-RS-001`: `0.21` risk probability (Legitimate High Value)
- `DEMO-RS-002`: `0.97` risk probability (Velocity & Device Anomaly)
- `DEMO-RS-003`: `0.00` risk probability (Normal Baseline)
- `DEMO-RS-004`: `0.78` risk probability (Hero Case — Conflicting Evidence)
- `DEMO-RS-005`: `1.00` risk probability (Subtle High Risk)

---

## 4. Database & Synthetic Dataset Integrity

- **Database Path**: `risolve.db` (SQLite 3)
- **Transaction Table Count**: 100 benchmark transactions
- **Merchant Table Count**: 10 distinct merchant accounts
- **Customer Table Count**: 5 distinct customer accounts
- **Risk Cases Table**: 5 pre-populated demo investigation cases
- **Audit Log Table**: Append-only event history pre-populated

---

## 5. Deployment Environment Assumptions

- **Python Runtime**: Python 3.13+
- **Frontend Engine**: Node.js v20+ / Vite 8.2.2 / React 19.0.0
- **Database Layer**: SQLite 3 file storage (or PostgreSQL equivalent for production)
- **API Framework**: FastAPI 0.110.0 + Uvicorn 0.29.0
- **Realtime Layer**: HTML5 EventSource Server-Sent Events (SSE) stream
