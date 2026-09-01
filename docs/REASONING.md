# AI Risk Reasoning Agent (Phase 4)

## 1. Purpose
The AI Risk Reasoning Agent serves as the intellectual interpretation layer of the RISOLVE platform. While Phase 2 calculates statistical probability and Phase 3 gathers contextual evidence, Phase 4 simulates a human fraud investigator. Its primary job is to weigh conflicting signals and propose a non-financial, advisory next step based strictly on evidence, not hallucination.

## 2. Architecture
The architecture flows as follows:
`Phase 3 InvestigationCase` -> `Reasoning Service (JSON Serialization)` -> `AI Provider (Prompt Injection)` -> `Structured LLM Output` -> `Pydantic Validation` -> `RiskReasoningResult API Response`.

By separating the deterministic gathering (Phase 3) from the probabilistic reasoning (Phase 4), we prevent the LLM from executing raw database queries or inventing non-existent historical data.

## 3. Why an LLM is Used
Machine Learning (Phase 2) excels at pattern recognition but fails at contextual explanation. An LLM provides human-readable synthesis. It can articulate *why* a customer's three-year tenure and clean dispute history logically outweighs the risk of them making an unusually large purchase on a new device.

## 4. Input & Output Schemas
- **Input:** The `InvestigationCase` Pydantic model from Phase 3, serialized to JSON.
- **Output:** The `RiskReasoningResult` Pydantic model. The LLM is explicitly instructed to format its output to match this schema.

## 5. Trust-Aware Reasoning & Conflict Handling
The core instruction to the AI is: **Do not treat risk signals as absolute proof of fraud.** It explicitly analyzes the `trust_evidence` and `conflicting_evidence` arrays. In cases like `DEMO-RS-004`, where strong risk overlaps with strong trust, the AI is prompted to recommend `REVIEW_RECOMMENDED` or `MANUAL_REVIEW` rather than assuming guilt.

## 6. Recommendation Categories
The AI is restricted to advisory actions:
- `ALLOW_WITH_MONITORING`
- `REQUEST_CUSTOMER_VERIFICATION`
- `MANUAL_REVIEW`
- `HOLD_FOR_ADDITIONAL_EVIDENCE`

It is structurally prohibited from executing financial actions (e.g., blocking, refunding).

## 7. AI Provider Abstraction & Mocking
To ensure reliability and portability, the LLM integration uses an abstract `AIProvider`. 
- `GeminiProvider`: Designed for live API usage.
- `MockProvider`: Designed for unit testing. It deterministically simulates LLM behavior based on the payload (e.g., recognizing conflict and returning `REVIEW_RECOMMENDED`). This guarantees that automated tests can run entirely offline without API keys or token costs.

## 8. Limitations
- The LLM's output is entirely dependent on the quality of the deterministic evidence provided in Phase 3. It cannot independently discover a signal if Phase 3 failed to extract it.
- Strict JSON adherence by the LLM can sometimes fail. A robust production implementation requires structural retry logic and fallback parsing if the LLM generates malformed JSON.
