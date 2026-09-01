# RISOLVE — Risk Intelligence & Pattern Analytics Architecture (Phase 12)

## 1. Overview
Phase 12 introduces a portfolio-level intelligence and pattern analytics layer to RISOLVE. It enables merchants and risk operations leaders to move beyond single-case investigation to understand ecosystem-wide risk trends, merchant risk patterns, signal distributions, AI vs human agreement dynamics, and emerging anomalies.

---

## 2. Core Architectural Philosophy
$$\text{Single Case Investigation} \longrightarrow \text{Portfolio-Level Risk Intelligence}$$

- **100% Read-Only Integrity**: All analytics calculations perform read-only aggregations over stored transaction records, risk cases, and audit events.
- **Zero Data Mutations**: Analytics queries **never** modify transaction records, `risk_label`s, ML probabilities, or model artifacts. No automated model retraining or payment gateway calls are triggered.
- **Neutral Terminology**: Merchants or patterns with elevated risk are designated as showing *"Elevated Risk Activity"* or *"Unusual Risk Pattern"*.

---

## 3. Key Analytics Components

### 3.1 Overview & Time-Series Trends
- **Configurable Time Horizons**: 7 Days, 30 Days, 90 Days, or All Time.
- **Key Metrics**: Total Transactions, Flagged Transactions, Portfolio Risk Rate (%), Average ML Risk Score (%), Reviewed Cases, Pending Cases, and Priority Breakdown (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).
- **Daily Time-Series**: Daily aggregation of transaction volume, flagged risk transactions, risk rate, and average ML score.

### 3.2 Evidence Signal Analytics
- **Risk Signals Breakdown**: Amount Anomaly, Velocity Anomaly, New Payment Instrument, New Device Signal, Location Anomaly, Behavior Change (counts and % of flagged cases).
- **Trust Signals Breakdown**: Customer Tenure > 180d, Previous Success Rate > 90%, Zero Disputes, Known Device, Known Payment Instrument.
- **Conflicting Evidence Analytics**: Identifies cases where strong risk signals exist alongside established trust counter-evidence (e.g. `DEMO-RS-004`).

### 3.3 Merchant & Customer Risk Intelligence
- **Merchant Risk Ranking**: Transaction volume, flagged transaction count, risk rate (%), average ML risk score, case count, confirmed risk outcomes, and verified legitimate outcomes per merchant.
- **Customer Behavioral Patterns**: Safe aggregation of customer transaction frequency, total spend, dispute counts, and new device frequency.

### 3.4 AI vs Human Decision & Outcome Intelligence
- **Agreement Rate %**: Percentage of human decisions aligning with initial AI recommendations.
- **Override Rate %**: Percentage of cases where human reviewers overrode AI recommendations.
- **Outcome Distribution**: Breakdown across `PENDING`, `VERIFIED_LEGITIMATE`, `CONFIRMED_RISK`, `INSUFFICIENT_EVIDENCE`.

### 3.5 Emerging Risk Pattern Alerts
- **Transparent Period Comparison**: Compares current $N$-day period against previous comparable $N$-day period.
- **Alert Generation**: Detects percentage changes in signal activity (e.g. *"Velocity-related cases increased 31% compared to previous 30-day period"*).
- **Severity Levels**: `CRITICAL` ($\ge +50\%$), `HIGH` ($\ge +25\%$), `MEDIUM` ($\ge +10\%$), `LOW`.

---

## 4. Backend API Endpoints
- `GET /api/risk-intelligence/overview` — Portfolio overview metrics.
- `GET /api/risk-intelligence/trends` — Time-series daily trend points.
- `GET /api/risk-intelligence/signals` — Risk vs Trust evidence signal counts and conflicting case statistics.
- `GET /api/risk-intelligence/merchants` — Merchant-level risk intelligence ranking.
- `GET /api/risk-intelligence/customers` — Customer behavior pattern analytics.
- `GET /api/risk-intelligence/ai-vs-human` — AI vs Human decision agreement & outcome distributions.
- `GET /api/risk-intelligence/emerging-patterns` — Period-over-period emerging risk pattern alerts.

---

## 5. Read-Only Safety Boundaries
- **No ML Retraining**: ML models, weights, and predictions remain 100% untouched.
- **No Automated Financial Actions**: No automated blocking, refunds, or payment calls.
- **Strict Data Integrity**: All queries execute as read-only SQLAlchemy aggregations.
