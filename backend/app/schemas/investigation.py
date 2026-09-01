from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class EvidenceItem(BaseModel):
    type: str
    severity: str  # 'low', 'medium', 'high'
    value: Optional[str] = None
    description: str

class RiskAssessment(BaseModel):
    risk_probability: float
    predicted_label: int
    model_name: str
    threshold: float

class InvestigationCase(BaseModel):
    case_id: str
    transaction_id: str
    
    transaction_context: Dict[str, Any]
    merchant_context: Dict[str, Any]
    customer_context: Dict[str, Any]
    
    risk_assessment: RiskAssessment
    
    risk_evidence: List[EvidenceItem]
    trust_evidence: List[EvidenceItem]
    
    conflicting_evidence: bool
    missing_evidence: List[str]
    
    investigation_status: str
