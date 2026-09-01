from pydantic import BaseModel
from typing import List

class RiskReasoningResult(BaseModel):
    case_id: str
    transaction_id: str
    
    overall_assessment: str  # LOW_RISK, REVIEW_RECOMMENDED, HIGH_RISK
    confidence: str          # low, medium, high
    
    ml_risk_probability: float
    
    risk_summary: str
    key_risk_factors: List[str]
    key_trust_factors: List[str]
    
    conflicting_evidence: List[str]
    reasoning: str
    
    recommended_next_step: str  # ALLOW_WITH_MONITORING, REQUEST_CUSTOMER_VERIFICATION, MANUAL_REVIEW, HOLD_FOR_ADDITIONAL_EVIDENCE
    
    missing_information: List[str]
    decision_basis: str
    limitations: List[str]
