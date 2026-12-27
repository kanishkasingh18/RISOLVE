from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
from datetime import datetime
from enum import Enum


class HumanDecisionEnum(str, Enum):
    ALLOW = "ALLOW"
    REQUEST_VERIFICATION = "REQUEST_VERIFICATION"
    MANUAL_REVIEW = "MANUAL_REVIEW"
    HOLD_FOR_EVIDENCE = "HOLD_FOR_EVIDENCE"
    ESCALATE = "ESCALATE"
    CONFIRM_RISK = "CONFIRM_RISK"


class FinalOutcomeEnum(str, Enum):
    PENDING = "PENDING"
    VERIFIED_LEGITIMATE = "VERIFIED_LEGITIMATE"
    CONFIRMED_RISK = "CONFIRMED_RISK"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class OverrideReasonEnum(str, Enum):
    STRONG_TRUST_EVIDENCE = "STRONG_TRUST_EVIDENCE"
    INSUFFICIENT_RISK_EVIDENCE = "INSUFFICIENT_RISK_EVIDENCE"
    CUSTOMER_VERIFIED = "CUSTOMER_VERIFIED"
    ADDITIONAL_EVIDENCE_AVAILABLE = "ADDITIONAL_EVIDENCE_AVAILABLE"
    FALSE_POSITIVE_SUSPECTED = "FALSE_POSITIVE_SUSPECTED"
    BUSINESS_CONTEXT = "BUSINESS_CONTEXT"
    OTHER = "OTHER"


class EvidenceFeedbackEnum(str, Enum):
    TRANSACTION_HISTORY = "Transaction History"
    CUSTOMER_HISTORY = "Customer History"
    MERCHANT_CONTEXT = "Merchant Context"
    DEVICE_INFORMATION = "Device Information"
    LOCATION_INFORMATION = "Location Information"
    PAYMENT_INSTRUMENT = "Payment Instrument"
    TRANSACTION_VELOCITY = "Transaction Velocity"
    BEHAVIORAL_HISTORY = "Behavioral History"
    AMOUNT_PATTERN = "AMOUNT_PATTERN"
    VELOCITY_PATTERN = "VELOCITY_PATTERN"
    DEVICE_SIGNAL = "DEVICE_SIGNAL"
    LOCATION_SIGNAL = "LOCATION_SIGNAL"
    SIMILAR_CASES = "SIMILAR_CASES"
    MISSING_EVIDENCE = "MISSING_EVIDENCE"
    OTHER = "Other"


class AIUsefulEnum(str, Enum):
    VERY_USEFUL = "VERY_USEFUL"
    USEFUL = "USEFUL"
    PARTIALLY_USEFUL = "PARTIALLY_USEFUL"
    NOT_USEFUL = "NOT_USEFUL"
    YES = "YES"
    PARTIALLY = "PARTIALLY"
    NO = "NO"



# Request Payloads
class HumanDecisionRequest(BaseModel):
    human_decision: str = Field(..., max_length=100)  # ALLOW, REQUEST_VERIFICATION, MANUAL_REVIEW, ESCALATE, CONFIRM_RISK
    decision_reason: Optional[str] = Field(default=None, max_length=500)
    reviewer_note: Optional[str] = Field(default=None, max_length=2000)
    override_reason: Optional[str] = Field(default=None, max_length=500)


class FinalOutcomeRequest(BaseModel):
    final_outcome: str = Field(..., max_length=100)  # PENDING, VERIFIED_LEGITIMATE, CONFIRMED_RISK, INSUFFICIENT_EVIDENCE


class FeedbackRequest(BaseModel):
    useful_evidence_types: List[str] = Field(default_factory=list)
    ai_recommendation_useful: Optional[str] = Field(default=None, max_length=50)  # YES, PARTIALLY, NO
    feedback_note: Optional[str] = Field(default=None, max_length=1000)


# Response Models
class AuditEventResponse(BaseModel):
    id: int
    case_id: Optional[int] = None
    transaction_id: str
    event_type: str
    event_timestamp: datetime
    actor_type: str
    actor_id: Optional[str] = None
    description: str

    model_config = ConfigDict(from_attributes=True)


class PotentialCaseDetail(BaseModel):
    transaction_id: str
    ml_risk_probability: float
    case_priority_score: float
    ai_recommendation: Optional[str] = None
    human_decision: Optional[str] = None
    final_outcome: str
    override_reason: Optional[str] = None
    explanation: str


class RiskOpsAnalyticsResponse(BaseModel):
    total_cases: int
    pending_reviews: int
    reviewed_cases: int
    confirmed_risk_count: int
    verified_legitimate_count: int
    insufficient_evidence_count: int
    ai_human_agreement_rate: Optional[float] = None  # None if 0 reviewed
    ai_override_rate: Optional[float] = None  # None if 0 reviewed
    average_review_time_seconds: Optional[float] = None
    priority_distribution: Dict[str, int]
    outcome_distribution: Dict[str, int]
    override_reasons: Dict[str, int] = Field(default_factory=dict)
    potential_false_positives_count: int
    potential_false_positives: List[PotentialCaseDetail]
    potential_missed_risk_count: int
    potential_missed_risk: List[PotentialCaseDetail]
