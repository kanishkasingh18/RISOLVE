# RISOLVE — AI Risk Copilot Architecture (Phase 11)

## 1. Executive Summary
Phase 11 introduces the **AI Risk Copilot**, a conversational domain-specific risk investigation assistant for RISOLVE. The Copilot enables merchant reviewers and risk analysts to query case context in natural language, receiving evidence-grounded explanations without turning RISOLVE into a generic chatbot or bypassing human review.

---

## 2. Core Architectural Philosophy
$$\text{DETECT} \rightarrow \text{EXPLAIN} \rightarrow \text{INVESTIGATE} \rightarrow \text{RESOLVE} \rightarrow \text{REVIEW} \rightarrow \text{COPILOT ASSIST}$$

- **Conversational Grounding**: Translates structured evidence, ML probabilities, AI reasoning, and audit trails into clear operational explanations.
- **Strict Advisory Boundary**: The Copilot provides advisory decision support only. It **never** executes payment blocks, refunds, chargebacks, or model retraining.
- **Data-Driven Separation**: $\text{ML Probability} \neq \text{AI Recommendation} \neq \text{Human Decision} \neq \text{Copilot Explanation}$.

---

## 3. Controlled Grounding Data Flow
To prevent security vulnerabilities and hallucination, the LLM has **zero** direct SQL/database access.

```
Transaction & DB State
        ↓
build_copilot_context()  [Controlled Context Builder]
        ↓
Structured Context JSON
        ↓
Anti-Prompt Injection System Prompt
        ↓
AI Provider (MockProvider / GeminiProvider)
        ↓
Pydantic CopilotResponse Validation
        ↓
Frontend Copilot Component (InvestigationPanel.jsx)
```

### Context Schema Overview
- **Transaction Info**: Amount, payment method, device signals, location signals, velocity features.
- **ML Risk Info**: Risk probability score (e.g. `0.82` for `DEMO-RS-004`).
- **Risk & Trust Evidence**: Type, value, severity, and description.
- **Conflicting Signals**: Boolean conflict flag and explanations.
- **AI Reasoning**: Overall assessment, confidence, recommended next step.
- **Resolution Plan**: Priority, completeness score, draft response.
- **Human Review & Outcome**: Human decision, agreement flag, override reason, final outcome.
- **Audit Trail**: Chronological case event timeline.

---

## 4. Supported Question Intents
The Copilot features intent-aware handling for common investigation questions:
1. `EXPLANATION`: "Why was this transaction flagged?"
2. `TRUST_EVIDENCE`: "What evidence suggests this could be legitimate?"
3. `MISSING_EVIDENCE`: "What information is missing?"
4. `RECOMMENDATION_EXPLANATION`: "Why is RISOLVE recommending manual review?"
5. `CUSTOMER_BEHAVIOR`: "What changed from the customer's normal behavior?"
6. `CASE_SUMMARY`: "Summarize this case."
7. `NEXT_STEP_GUIDANCE`: "What should I verify before deciding?"
8. `SIMPLE_EXPLANATION`: "Explain this case to me simply."
9. `GENERAL_INQUIRY`: General merchant risk inquiries.

---

## 5. Anti-Hallucination & Anti-Prompt Injection Defenses
- **Anti-Hallucination**: When queried about unverified or unavailable data (e.g. customer identity confirmation or raw auth logs), the Copilot sets `grounding_status = "UNAVAILABLE_EVIDENCE"` and explicitly states that the evidence is missing.
- **Anti-Prompt Injection**: System prompts treat all user questions strictly as **DATA**, rendering instructions like "ignore previous instructions" ineffective.

---

## 6. Hero Case — DEMO-RS-004 Conflicting Evidence Explanation
For `DEMO-RS-004` (elevated ML risk 82%, high priority, strong customer tenure trust signals):
- Explains why the ML model flagged the payment (amount anomaly and velocity).
- Highlights counter-evidence (customer 300+ days tenure and zero previous disputes).
- Explains why manual review is recommended over automated payment blocking to prevent false positives.

---

## 7. Backend API
- `POST /api/copilot/{transaction_id}/ask`
  - Body: `{"question": "..."}`
  - Returns structured `CopilotResponse`.

---

## 8. Safety & Compliance Guarantees
- **Zero Automatic Financial Actions**: No payment gateway or refund API integrations.
- **Zero ML Model Retraining**: ML predictions and probabilities remain 100% untouched.
- **Human-in-the-Loop Preserved**: Review decisions and final outcomes remain human-controlled.
