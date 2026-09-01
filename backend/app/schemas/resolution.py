from pydantic import BaseModel
from typing import List

class ResolutionPlan(BaseModel):
    case_status: str
    recommended_action: str
    reason: str
    priority: str  # LOW, MEDIUM, HIGH
    evidence_completeness: str
    available_evidence: List[str]
    missing_evidence: List[str]
    merchant_action: str
    customer_action: str
    draft_response: str
    confidence: str
