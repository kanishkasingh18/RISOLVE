from sqlalchemy import Column, Integer, String, Text, DateTime
from datetime import datetime, timezone
from app.database.session import Base

class CaseAuditEvent(Base):
    __tablename__ = "case_audit_events"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, index=True, nullable=True)
    transaction_id = Column(String, index=True, nullable=False)
    event_type = Column(String, nullable=False)
    event_timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    actor_type = Column(String, nullable=False)  # SYSTEM, AI, HUMAN
    actor_id = Column(String, nullable=True)     # username or system component ID
    description = Column(Text, nullable=False)
