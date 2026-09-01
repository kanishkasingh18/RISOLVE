from sqlalchemy.orm import Session
from app.schemas.resolution import ResolutionPlan
from app.services.investigation import build_investigation_case
from app.services.risk_reasoning import reason_about_case
from app.ai.provider import get_ai_provider
from app.ai.prompts.resolution import build_resolution_prompt

def build_resolution_plan(db: Session, transaction_id: str, is_hallucination_test: bool = False) -> ResolutionPlan:
    # 1. Build Phase 3 Investigation
    case = build_investigation_case(db, transaction_id)
    if not case:
        return None
        
    # 2. Get Phase 4 Reasoning
    reasoning = reason_about_case(case)
    
    # 3. Calculate Deterministic Resolution Rules
    # Priority Logic
    priority = "LOW"
    if reasoning.recommended_next_step in ["HIGH_RISK", "HOLD_FOR_ADDITIONAL_EVIDENCE"]:
        priority = "HIGH"
    elif reasoning.recommended_next_step in ["REVIEW_RECOMMENDED", "MANUAL_REVIEW", "REQUEST_CUSTOMER_VERIFICATION"]:
        priority = "MEDIUM"
    if case.conflicting_evidence:
        priority = "MEDIUM"  # Conflict implies it needs human review, shouldn't be LOW
        
    # Evidence Completeness
    available_count = len(case.risk_evidence) + len(case.trust_evidence) + 2  # context + ML score
    missing_count = len(case.missing_evidence)
    total_count = available_count + missing_count
    
    if total_count == 0:
        completeness = "0% available"
    else:
        percentage = int((available_count / total_count) * 100)
        completeness = f"{percentage}% available ({available_count}/{total_count} signals)"
        
    # 4. Generate AI Draft Response
    case_json = case.model_dump_json(indent=2)
    reasoning_json = reasoning.model_dump_json(indent=2)
    
    prompt = build_resolution_prompt(case_json, reasoning_json)
    if is_hallucination_test:
        prompt += "\nHALLUCINATION_TEST"
        
    provider = get_ai_provider()
    
    # The provider is expected to return the ResolutionPlan dict
    result_dict = provider.generate_structured_response(prompt, ResolutionPlan)
    
    # Ensure our deterministic overrides take precedence over LLM output
    result_dict["priority"] = priority
    result_dict["evidence_completeness"] = completeness
    result_dict["recommended_action"] = reasoning.recommended_next_step
    
    # Extract available and missing natively from deterministic data rather than letting AI hallucinate them
    result_dict["available_evidence"] = [e.type for e in case.risk_evidence] + [e.type for e in case.trust_evidence]
    result_dict["missing_evidence"] = [m for m in case.missing_evidence]
    
    return ResolutionPlan(**result_dict)
