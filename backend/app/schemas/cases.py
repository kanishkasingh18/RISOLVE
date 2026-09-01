from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class RiskCaseResponse(BaseModel):
    transaction_id: str
    status: str
    review_note: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    reviewed_at: Optional[datetime] = None

    # Phase 9 fields
    human_decision: Optional[str] = None
    decision_reason: Optional[str] = None
    final_outcome: Optional[str] = "PENDING"
    decision_timestamp: Optional[datetime] = None
    review_duration_seconds: Optional[int] = None
    ai_recommendation: Optional[str] = None
    ai_human_agreement: Optional[bool] = None
    override_reason: Optional[str] = None
    reviewer_id: Optional[str] = "Demo Reviewer"
    useful_evidence_types: Optional[str] = None
    ai_recommendation_useful: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

from pydantic import BaseModel, ConfigDict, Field

class ReviewNoteRequest(BaseModel):
    note: str = Field(..., max_length=2000)

