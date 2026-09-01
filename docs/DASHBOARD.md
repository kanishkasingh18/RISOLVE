# Merchant Investigation Dashboard (Phase 5)

## 1. Purpose
The RISOLVE Dashboard transforms the underlying ML and Investigation Engine into a usable, merchant-facing investigation workflow. It visually communicates the entire decision journey: detecting a transaction, highlighting risk, presenting trust signals, exposing conflict, and generating an AI reasoning summary with recommended next steps.

## 2. Architecture & Tech Stack
- **Frontend Framework:** React via Vite
- **Styling:** TailwindCSS
- **Icons:** `lucide-react`
- **Data Fetching:** Standard `fetch` mapped to backend APIs (`/api/transactions`, `/api/investigations`, `/api/reasoning`).

## 3. Core Components
- **Dashboard (`Dashboard.jsx`):** The main container managing the master-detail view layout.
- **Transaction List (`TransactionList.jsx`):** A sidebar listing recent transactions, prioritizing explicitly labeled "Demo Cases". 
- **Overview Metrics (`OverviewMetrics.jsx`):** High-level operational statistics.
- **Investigation Panel (`InvestigationPanel.jsx`):** The primary view, rendering when a transaction is selected.

## 4. The Investigation Panel UX
The dashboard deliberately avoids traditional "analytics dashboard" tropes (too many charts) and instead focuses heavily on a clean, hierarchical investigation format:
1. **Header & ML Score:** Immediately shows the statistical risk output.
2. **AI Recommendation Card:** Puts the AI reasoning and action at the top so the reviewer knows the system's stance immediately.
3. **Conflicting Evidence Banner:** A highly visible amber alert that triggers specifically when the investigation engine detects a clash between risk and trust (e.g., `DEMO-RS-004`).
4. **Side-by-Side Evidence:** The `Risk Evidence` (Red) and `Trust Evidence` (Emerald) are given equal visual weighting, reinforcing that RISOLVE respects customer history.
5. **Missing Information:** Transparently lists what data isn't available.

## 5. Security & Limitations
- **No Financial Actions:** The dashboard only displays recommendations (`MANUAL REVIEW`, etc.). There are no functional buttons that execute financial state changes.
- **Read-Only:** The dashboard only pulls data via `GET` requests. It cannot mutate investigations.
- **No Chat Interface:** Explicitly avoids generic ChatGPT UI. The AI is positioned strictly as an asynchronous "Risk Assessment" block.
