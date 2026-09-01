from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict


class PriorityBreakdown(BaseModel):
    CRITICAL: int = 0
    HIGH: int = 0
    MEDIUM: int = 0
    LOW: int = 0


class OverviewMetricsResponse(BaseModel):
    total_transactions: int
    flagged_transactions: int
    risk_rate_pct: float
    avg_ml_risk_prob: float
    total_cases: int
    reviewed_cases: int
    pending_cases: int
    priority_breakdown: PriorityBreakdown

    model_config = ConfigDict(from_attributes=True)


class TrendPoint(BaseModel):
    date_str: str
    total_transactions: int
    flagged_transactions: int
    risk_rate_pct: float
    avg_ml_risk_prob: float
    cases_created: int
    cases_reviewed: int


class TrendsResponse(BaseModel):
    period_days: Optional[int]
    points: List[TrendPoint]

    model_config = ConfigDict(from_attributes=True)


class SignalAnalyticsItem(BaseModel):
    signal_name: str
    category: str  # RISK or TRUST
    count: int
    percentage_of_flagged: float


class SignalsResponse(BaseModel):
    risk_signals: List[SignalAnalyticsItem]
    trust_signals: List[SignalAnalyticsItem]
    conflicting_cases_count: int
    conflicting_cases_pct: float

    model_config = ConfigDict(from_attributes=True)


class MerchantRiskItem(BaseModel):
    merchant_id: str
    business_name: str
    transaction_count: int
    flagged_count: int
    risk_rate_pct: float
    avg_ml_risk_prob: float
    case_count: int
    confirmed_risk_count: int
    verified_legitimate_count: int


class MerchantsResponse(BaseModel):
    merchants: List[MerchantRiskItem]

    model_config = ConfigDict(from_attributes=True)


class CustomerPatternItem(BaseModel):
    customer_id: str
    transaction_count: int
    flagged_count: int
    risk_rate_pct: float
    total_spent: float
    dispute_count: int
    new_device_count: int

    model_config = ConfigDict(from_attributes=True)


class CustomersResponse(BaseModel):
    customers: List[CustomerPatternItem]

    model_config = ConfigDict(from_attributes=True)


class AIvsHumanResponse(BaseModel):
    total_reviewed: int
    agreement_count: int
    agreement_rate_pct: Optional[float]
    override_count: int
    override_rate_pct: Optional[float]
    ai_recommendation_distribution: Dict[str, int]
    human_decision_distribution: Dict[str, int]
    outcome_distribution: Dict[str, int]

    model_config = ConfigDict(from_attributes=True)


class EmergingPatternAlert(BaseModel):
    metric: str
    signal_name: str
    current_period_count: int
    previous_period_count: int
    pct_change: float
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    description: str


class EmergingPatternsResponse(BaseModel):
    period_days: int
    alerts: List[EmergingPatternAlert]

    model_config = ConfigDict(from_attributes=True)
