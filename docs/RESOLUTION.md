# Risk Resolution Assistant (Phase 6)

## 1. Purpose
The Risk Resolution Assistant bridges the gap between understanding a risk and taking action on it. While Phase 4 (AI Reasoning) explains the case, Phase 6 generates an actionable, evidence-grounded **Resolution Plan**. It outlines priority, evidence completeness, missing information, and prepares an editable draft response to assist the merchant/reviewer in taking the final advisory action.

## 2. Architecture
The architecture flows as follows:
`Phase 3 InvestigationCase` + `Phase 4 ReasoningResult` -> `Resolution Service (Deterministic rules + AI formatting)` -> `ResolutionPlan API Response`.

The system strictly sandboxes the AI. The AI does not have database access. It only sees the JSON payloads from the previous phases, mathematically preventing it from hallucinating historical events, chargeback records, or IP logs that don't exist.

## 3. Deterministic Safety Boundaries
We intentionally chose NOT to let the AI determine everything.
- **Priority Logic:** Priority is assigned deterministically in code based on the AI's Phase 4 recommendation and the Phase 3 Conflict flag.
- **Evidence Completeness:** Calculated deterministically by counting available Phase 3 signals vs. missing signals.
- **Action Mapping:** The AI cannot invent actions; it must adhere to the Phase 4 action categories (e.g., `MANUAL_REVIEW`, `ALLOW_WITH_MONITORING`).

## 4. Draft Response Generation & Grounding
The AI generates a `draft_response`. The prompt explicitly instructs the LLM:
> "Use ONLY the provided JSON context. Do not invent authentication events... If missing, state 'Not available'."

This was tested explicitly via a **Hallucination Test** in `test_resolution.py`, proving the system admits missing data rather than fabricating it.

## 5. UI Integration (Resolution Center)
The frontend `InvestigationPanel` now includes a robust **Resolution Center**.
- It clearly tags the Case Priority (High/Medium/Low).
- It provides a visual **Evidence Checklist** (Available vs. Still Needed).
- It displays the AI-generated Draft Response in an editable `<textarea>`, providing a "Copy Draft" button.
- It reinforces the philosophy that RISOLVE is advisory: The merchant must click "Copy" and finalize the action themselves. No automated financial execution is built in.
