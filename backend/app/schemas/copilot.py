from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from enum import Enum


class CopilotIntentEnum(str, Enum):
    EXPLANATION = "EXPLANATION"
    TRUST_EVIDENCE = "TRUST_EVIDENCE"
    MISSING_EVIDENCE = "MISSING_EVIDENCE"
    RECOMMENDATION_EXPLANATION = "RECOMMENDATION_EXPLANATION"
    CUSTOMER_BEHAVIOR = "CUSTOMER_BEHAVIOR"
    CASE_SUMMARY = "CASE_SUMMARY"
    NEXT_STEP_GUIDANCE = "NEXT_STEP_GUIDANCE"
    SIMPLE_EXPLANATION = "SIMPLE_EXPLANATION"
    GENERAL_INQUIRY = "GENERAL_INQUIRY"


class GroundingStatusEnum(str, Enum):
    GROUNDED = "GROUNDED"
    PARTIALLY_GROUNDED = "PARTIALLY_GROUNDED"
    UNAVAILABLE_EVIDENCE = "UNAVAILABLE_EVIDENCE"


class CopilotRequest(BaseModel):
    question: str = Field(..., description="Natural language question about the current case", min_length=1, max_length=500)


class CopilotResponse(BaseModel):
    answer: str = Field(..., description="Conversational, grounded response text")
    intent: CopilotIntentEnum = Field(default=CopilotIntentEnum.GENERAL_INQUIRY, description="Identified question intent")
    confidence: str = Field(default="high", description="Confidence level: high, medium, low")
    cited_evidence: List[str] = Field(default_factory=list, description="List of evidence types/names cited in answer")
    relevant_risk_signals: List[str] = Field(default_factory=list, description="Relevant risk evidence items")
    relevant_trust_signals: List[str] = Field(default_factory=list, description="Relevant trust evidence items")
    missing_information: List[str] = Field(default_factory=list, description="Missing evidence or unavailable context")
    recommended_next_step: Optional[str] = Field(default=None, description="Advisory recommended next step")
    grounding_status: GroundingStatusEnum = Field(default=GroundingStatusEnum.GROUNDED, description="Evidence grounding evaluation")
    disclaimer: str = Field(
        default="RISOLVE Copilot is advisory only and does not execute automatic payment actions.",
        description="Standard risk operations advisory disclaimer"
    )

    model_config = ConfigDict(from_attributes=True)
