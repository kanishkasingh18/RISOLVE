from sqlalchemy.orm import Session
from app.schemas.investigation import InvestigationCase
from app.schemas.reasoning import RiskReasoningResult
from app.ai.provider import get_ai_provider
from app.ai.prompts.risk_reasoning import build_reasoning_prompt
from app.services.investigation import build_investigation_case

def reason_about_case(investigation_case: InvestigationCase) -> RiskReasoningResult:
    """
    Takes an InvestigationCase, serializes it to JSON, passes it to the AI provider
    with the reasoning prompt, and returns a strongly-typed RiskReasoningResult.
    """
    case_json = investigation_case.model_dump_json(indent=2)
    prompt = build_reasoning_prompt(case_json)
    
    provider = get_ai_provider()
    
    # Provider returns a dictionary matching the schema
    result_dict = provider.generate_structured_response(prompt, RiskReasoningResult)
    
    # Enforce Pydantic validation
    return RiskReasoningResult(**result_dict)

def build_and_reason(db: Session, transaction_id: str) -> RiskReasoningResult:
    """Convenience function for the API endpoint"""
    case = build_investigation_case(db, transaction_id)
    if not case:
        return None
        
    return reason_about_case(case)
