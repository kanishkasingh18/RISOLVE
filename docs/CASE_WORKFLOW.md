# Phase 7: Interactive Case Investigation Workflow

## Overview
Phase 7 elevates RISOLVE from a static analytics dashboard to an interactive **Risk Investigation Workbench**. It introduces a persistent human-in-the-loop lifecycle, ensuring investigations follow a logical sequence while strictly isolating workflow states from the underlying transaction and ML ground truths.

## Data Separation Principle
The core architectural principle enforced in this phase is strict data isolation:
- **`transactions` table:** Stores the raw payment record, ground truth `risk_label`, and the immutable `ml_risk_probability`.
- **`risk_cases` table (NEW):** Stores the human investigation workflow state (`status`, `review_note`, `reviewed_at`).

**Why?** Updating a case to "REVIEWED" must never back-propagate into the `transactions` table and alter the ML probability or ground truth. The system remains purely advisory.

## Case Lifecycle
1. **`NEW`**: A transaction enters the system. It has an ML score but no investigation has occurred.
2. **`INVESTIGATING`**: The user clicks "Investigate Case". The system visually indicates that it is gathering evidence, fetching AI reasoning, and preparing a resolution.
3. **`REVIEW_READY`**: The investigation payload is delivered to the UI. The merchant reviews the context, conflicts, and AI Draft Response.
4. **`REVIEWED`**: The human reviewer adds an optional note and clicks "Mark as Reviewed". The case is closed.

## APIs Introduced
- `GET /api/cases/{transaction_id}`: Fetch current case state.
- `POST /api/cases/{transaction_id}/investigate`: Move from `NEW` to `REVIEW_READY`.
- `POST /api/cases/{transaction_id}/review`: Move to `REVIEWED` and attach a note.

## Safety & Boundaries
- Idempotency ensures duplicate case rows are not created.
- The UI strictly differentiates between **AI Assessment** and **Human Review**.
- No automated emails, database deletions, or financial API requests are made.
