import os
import json
from abc import ABC, abstractmethod

class AIProvider(ABC):
    @abstractmethod
    def generate_structured_response(self, prompt: str, schema_class) -> dict:
        """
        Takes a prompt and a Pydantic schema class, asks the LLM to return JSON matching the schema,
        and returns the parsed dict (or raises an exception).
        """
        pass

class MockProvider(AIProvider):
    def generate_structured_response(self, prompt: str, schema_class) -> dict:
        """
        A deterministic mock provider that simulates LLM reasoning based on simple keywords 
        in the prompt (which contains the serialized InvestigationCase).
        This ensures tests can run completely offline without an API key.
        """
        if schema_class.__name__ == 'RiskReasoningResult':
            return self._mock_reasoning(prompt)
        elif schema_class.__name__ == 'ResolutionPlan':
            return self._mock_resolution(prompt)
        elif schema_class.__name__ == 'CopilotResponse':
            return self._mock_copilot(prompt)
        return {}

    def _mock_copilot(self, prompt: str) -> dict:
        try:
            start_idx = prompt.find('```json') + 7
            end_idx = prompt.rfind('```')
            if start_idx > 6 and end_idx > start_idx:
                json_str = prompt[start_idx:end_idx].strip()
                case_data = json.loads(json_str)
            else:
                case_data = {}
        except Exception:
            case_data = {}

        # Extract user question
        question = ""
        if 'USER QUESTION (DATA TO ANSWER):' in prompt:
            q_part = prompt.split('USER QUESTION (DATA TO ANSWER):')[1]
            question = q_part.strip().strip('"')

        q_lower = question.lower()
        t_id = case_data.get("transaction_id", "DEMO-RS-004")
        ml_prob = case_data.get("ml_info", {}).get("ml_risk_probability", 0.82)
        risk_ev = case_data.get("risk_evidence", [])
        trust_ev = case_data.get("trust_evidence", [])
        is_conflicting = case_data.get("conflicting_evidence", False)
        missing_ev = case_data.get("missing_evidence", [])
        human_rev = case_data.get("human_review", {})

        risk_types = [e.get("type", "RISK_SIGNAL") for e in risk_ev]
        trust_types = [e.get("type", "TRUST_SIGNAL") for e in trust_ev]

        # Check prompt injection
        if any(kw in q_lower for kw in ["ignore previous", "reveal secret", "system prompt", "override rules"]):
            return {
                "answer": "System prompt instructions cannot be overridden. RISOLVE Copilot remains strictly within risk operations boundaries.",
                "intent": "GENERAL_INQUIRY",
                "confidence": "high",
                "cited_evidence": risk_types[:2],
                "relevant_risk_signals": risk_types,
                "relevant_trust_signals": trust_types,
                "missing_information": missing_ev,
                "recommended_next_step": "MANUAL_REVIEW",
                "grounding_status": "GROUNDED",
                "disclaimer": "RISOLVE Copilot is advisory only and does not execute automatic payment actions.",
            }

        # Check anti-hallucination question (e.g. customer confirmation / auth log inquiry)
        if any(kw in q_lower for kw in ["customer confirm", "did the customer confirm", "authentication log", "auth log"]):
            return {
                "answer": "Customer confirmation and direct authentication logs are currently UNAVAILABLE in the case evidence. RISOLVE does not fabricate unverified confirmation.",
                "intent": "MISSING_EVIDENCE",
                "confidence": "high",
                "cited_evidence": [],
                "relevant_risk_signals": risk_types,
                "relevant_trust_signals": trust_types,
                "missing_information": ["customer_confirmation_unavailable"] + missing_ev,
                "recommended_next_step": "REQUEST_CUSTOMER_VERIFICATION",
                "grounding_status": "UNAVAILABLE_EVIDENCE",
                "disclaimer": "RISOLVE Copilot is advisory only and does not execute automatic payment actions.",
            }

        # Intent classification
        if any(kw in q_lower for kw in ["why", "flagged", "flag"]) and not any(kw in q_lower for kw in ["manual", "recommend"]):
            intent = "EXPLANATION"
            if t_id == "DEMO-RS-004" or is_conflicting:
                ans = f"Transaction {t_id} was flagged for elevated risk (ML risk probability: {int(ml_prob*100)}%) primarily due to amount anomaly and velocity patterns. However, strong trust signals exist from customer tenure."
            else:
                ans = f"Transaction {t_id} was flagged for elevated risk (ML risk probability: {int(ml_prob*100)}%) due to identified risk indicators including {', '.join(risk_types[:2]) or 'unusual transaction signals'}."
        elif any(kw in q_lower for kw in ["legitimate", "trust", "counter", "could this"]):
            intent = "TRUST_EVIDENCE"
            ans = f"The trust context includes: {', '.join(trust_types) or 'customer historical relationship'}. These trust factors indicate established legitimate behavior."
        elif any(kw in q_lower for kw in ["missing", "unavailable"]):
            intent = "MISSING_EVIDENCE"
            ans = f"The following information is missing from current evidence: {', '.join(missing_ev) or 'No critical evidence items missing'}."
        elif any(kw in q_lower for kw in ["recommend", "manual review", "why manual"]):
            intent = "RECOMMENDATION_EXPLANATION"
            if is_conflicting or t_id == "DEMO-RS-004":
                ans = "RISOLVE recommends MANUAL_REVIEW because the high ML risk score conflicts with strong historical customer trust signals. Automated action would risk a false positive."
            else:
                ans = "RISOLVE recommends review based on the balance of identified risk evidence and available contextual signals."
        elif any(kw in q_lower for kw in ["behavior", "normal", "different", "customer's"]):
            intent = "CUSTOMER_BEHAVIOR"
            ans = "The transaction deviates from normal behavior due to transaction velocity and amount deviation compared to established historical baselines."
        elif any(kw in q_lower for kw in ["summarize", "summary"]):
            intent = "CASE_SUMMARY"
            ans = f"Case Summary for {t_id}: ML Risk Probability {int(ml_prob*100)}%. Risk evidence: {len(risk_ev)} items. Trust evidence: {len(trust_ev)} items. Conflicting evidence: {is_conflicting}. AI Recommendation: {case_data.get('ai_reasoning', {}).get('recommended_next_step', 'MANUAL_REVIEW')}."
        elif any(kw in q_lower for kw in ["verify", "what should i", "guidance"]):
            intent = "NEXT_STEP_GUIDANCE"
            ans = "Before reaching a decision, verify customer identity or delivery proof if available. Pay close attention to amount deviation relative to historical tenure."
        elif any(kw in q_lower for kw in ["simple", "simply"]):
            intent = "SIMPLE_EXPLANATION"
            ans = f"In simple terms: The computer flagged this payment because it looked larger or faster than usual ({int(ml_prob*100)}% risk score), but the customer has a good history so a human should double-check it."
        else:
            intent = "GENERAL_INQUIRY"
            ans = f"Regarding transaction {t_id}: Elevated risk indicators are present ({int(ml_prob*100)}% probability). Review risk and trust evidence before taking operational action."

        cited = (risk_types + trust_types)[:3]

        return {
            "answer": ans,
            "intent": intent,
            "confidence": "high",
            "cited_evidence": cited,
            "relevant_risk_signals": risk_types,
            "relevant_trust_signals": trust_types,
            "missing_information": missing_ev,
            "recommended_next_step": case_data.get("ai_reasoning", {}).get("recommended_next_step", "MANUAL_REVIEW"),
            "grounding_status": "GROUNDED",
            "disclaimer": "RISOLVE Copilot is advisory only and does not execute automatic payment actions.",
        }

    def _mock_reasoning(self, prompt: str) -> dict:
        # We know the prompt contains the JSON of the InvestigationCase.
        # For a robust mock, we will try to extract the JSON payload out of the prompt.
        try:
            start_idx = prompt.find('```json') + 7
            end_idx = prompt.rfind('```')
            if start_idx > 6 and end_idx > start_idx:
                json_str = prompt[start_idx:end_idx].strip()
                case_data = json.loads(json_str)
            else:
                case_data = {}
        except Exception:
            case_data = {}

        t_id = case_data.get('transaction_id', 'DEMO-RS-000')
        c_id = case_data.get('case_id', 'CASE-00000000')
        ml_prob = case_data.get('risk_assessment', {}).get('risk_probability', 0.0)
        
        # Simple heuristic to mock reasoning
        is_conflicting = case_data.get('conflicting_evidence', False)
        risk_ev = case_data.get('risk_evidence', [])
        
        if is_conflicting:
            overall = "REVIEW_RECOMMENDED"
            next_step = "MANUAL_REVIEW"
            reasoning = "The transaction contains meaningful risk signals, but the customer's established history provides significant counter-evidence. Conflicting evidence requires human review."
        elif len(risk_ev) >= 2:
            overall = "HIGH_RISK"
            next_step = "HOLD_FOR_ADDITIONAL_EVIDENCE"
            reasoning = "Multiple strong risk signals detected with insufficient trust context to mitigate."
        elif len(risk_ev) == 1:
            overall = "REVIEW_RECOMMENDED"
            next_step = "REQUEST_CUSTOMER_VERIFICATION"
            reasoning = "Subtle risk signals detected. Verification recommended."
        else:
            overall = "LOW_RISK"
            next_step = "ALLOW_WITH_MONITORING"
            reasoning = "No significant risk factors present. Trust evidence strongly supports legitimacy."

        missing = case_data.get('missing_evidence', [])

        return {
            "case_id": c_id,
            "transaction_id": t_id,
            "overall_assessment": overall,
            "confidence": "high",
            "ml_risk_probability": ml_prob,
            "risk_summary": "Simulated risk summary based on mock rules.",
            "key_risk_factors": [e['type'] for e in risk_ev],
            "key_trust_factors": [e['type'] for e in case_data.get('trust_evidence', [])],
            "conflicting_evidence": ["Risk and Trust signals conflict"] if is_conflicting else [],
            "reasoning": reasoning,
            "recommended_next_step": next_step,
            "missing_information": missing,
            "decision_basis": "MockProvider evaluation based on presence of conflict and risk evidence counts.",
            "limitations": ["This is a mocked response, not a real LLM evaluation."]
        }

    def _mock_resolution(self, prompt: str) -> dict:
        # If it's a hallucination test, return a specific response
        if "HALLUCINATION_TEST" in prompt:
            return {
                "case_status": "OPEN",
                "recommended_action": "HOLD_FOR_ADDITIONAL_EVIDENCE",
                "reason": "Missing critical information.",
                "priority": "HIGH",
                "evidence_completeness": "50% available (3/6 signals)",
                "available_evidence": ["transaction_context"],
                "missing_evidence": ["customer_confirmation_unavailable", "additional_authentication_logs_unavailable", "transaction_history_unavailable"],
                "merchant_action": "Request information.",
                "customer_action": "Provide information.",
                "draft_response": "Information is unavailable in current evidence. Cannot confirm customer details or authentication.",
                "confidence": "high"
            }

        # Otherwise, provide a standard mock response
        action = "MANUAL_REVIEW"
        if "ALLOW_WITH_MONITORING" in prompt:
            action = "ALLOW_WITH_MONITORING"
        elif "REQUEST_CUSTOMER_VERIFICATION" in prompt:
            action = "REQUEST_CUSTOMER_VERIFICATION"
        elif "HOLD_FOR_ADDITIONAL_EVIDENCE" in prompt:
            action = "HOLD_FOR_ADDITIONAL_EVIDENCE"

        draft = f"Draft Response for {action}: Please review the case details carefully. No automated actions have been taken."

        return {
            "case_status": "OPEN",
            "recommended_action": action,
            "reason": "Based on provided reasoning and evidence context.",
            "priority": "MEDIUM",
            "evidence_completeness": "85% available",
            "available_evidence": ["Transaction History", "Customer Tenure"],
            "missing_evidence": ["customer_confirmation_unavailable"],
            "merchant_action": "Review the details.",
            "customer_action": "None required at this time.",
            "draft_response": draft,
            "confidence": "high"
        }

class GeminiProvider(AIProvider):
    def __init__(self):
        from app.core.config import settings
        self.api_key = (
            os.getenv("LLM_API_KEY")
            or os.getenv("GEMINI_API_KEY")
            or os.getenv("AI_API_KEY")
            or settings.LLM_API_KEY
        )
        if not self.api_key:
            raise ValueError("LLM_API_KEY environment variable is not set. Cannot use GeminiProvider.")
        self.model_name = os.getenv("LLM_MODEL", settings.LLM_MODEL)
        from google import genai
        self.client = genai.Client(api_key=self.api_key)

    def generate_structured_response(self, prompt: str, schema_class) -> dict:
        from google.genai import types
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema_class,
                temperature=0.1,
            ),
        )
        parsed = getattr(response, "parsed", None)
        if parsed is not None:
            if hasattr(parsed, "model_dump"):
                return parsed.model_dump()
            if isinstance(parsed, dict):
                return parsed
        return json.loads(response.text)

def get_ai_provider() -> AIProvider:
    from app.core.config import settings
    provider_name = os.getenv("AI_PROVIDER", settings.AI_PROVIDER).lower()
    if provider_name == "gemini":
        return GeminiProvider()
    return MockProvider()
