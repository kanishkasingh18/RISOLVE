from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from datetime import datetime, timezone
from app.database.session import Base

class RiskCase(Base):
    __tablename__ = "risk_cases"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, unique=True, index=True)
    status = Column(String, default="NEW")  # NEW, INVESTIGATING, REVIEW_READY, REVIEWED
    review_note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    reviewed_at = Column(DateTime, nullable=True)

    # Phase 9 additions
    human_decision = Column(String, nullable=True)  # ALLOW, REQUEST_VERIFICATION, MANUAL_REVIEW, ESCALATE, CONFIRM_RISK
    decision_reason = Column(String, nullable=True)
    reviewer_note = Column(Text, nullable=True)
    final_outcome = Column(String, default="PENDING", nullable=True)  # PENDING, VERIFIED_LEGITIMATE, CONFIRMED_RISK, INSUFFICIENT_EVIDENCE
    decision_timestamp = Column(DateTime, nullable=True)
    review_duration_seconds = Column(Integer, nullable=True)
    ai_recommendation = Column(String, nullable=True)
    ai_human_agreement = Column(Boolean, nullable=True)
    override_reason = Column(String, nullable=True)
    reviewer_id = Column(String, default="Demo Reviewer", nullable=True)
    useful_evidence_types = Column(Text, nullable=True)  # JSON-serialized list
    ai_recommendation_useful = Column(String, nullable=True)  # YES, PARTIALLY, NO
    investigation_started_at = Column(DateTime, nullable=True)
    review_ready_at = Column(DateTime, nullable=True)
