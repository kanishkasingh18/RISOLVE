from pydantic import BaseModel
from typing import List, Optional


class EvidenceImportance(BaseModel):
    """A single evidence item ranked by importance."""
    type: str
    severity: str
    importance_score: float  # 0-100
    rank: int
    description: str
    value: Optional[str] = None


class MissingEvidenceAction(BaseModel):
    """A missing evidence item enriched with rationale and next action."""
    missing_info: str
    why_it_matters: str
    recommended_next_action: str


class SimilarCaseSummary(BaseModel):
    """A single historical similar case."""
    transaction_id: str
    similarity_score: float
    risk_label: int  # 0 = legitimate, 1 = risky
    amount: float
    scenario_type: str
    timestamp: str
    similarity_reason: str


class SimilarCasesResult(BaseModel):
    """Aggregated result of historical similarity search."""
    total: int
    legitimate_count: int
    risky_count: int
    historical_risky_rate_pct: float
    cases: List[SimilarCaseSummary]
    summary: str


class CaseIntelligenceResponse(BaseModel):
    """The complete Case Intelligence payload for a transaction."""
    transaction_id: str

    # Scores (kept separate)
    ml_risk_probability: float
    case_priority_score: float  # 0-100
    priority_level: str  # LOW, MEDIUM, HIGH, CRITICAL

    # Explanation
    attention_summary: str

    # Ranked evidence
    top_risk_evidence: List[EvidenceImportance]
    top_trust_evidence: List[EvidenceImportance]

    # Conflict & completeness
    conflicting_evidence: bool
    evidence_completeness_pct: float

    # Missing evidence with actions
    missing_evidence_actions: List[MissingEvidenceAction]

    # Historical similarity
    similar_cases: SimilarCasesResult
    historical_case_summary: str

    # Recommended action (carried from Phase 4)
    recommended_next_step: str
