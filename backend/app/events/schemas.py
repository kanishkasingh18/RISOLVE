from enum import Enum
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import uuid
from pydantic import BaseModel, Field


class EventType(str, Enum):
    TRANSACTION_RECEIVED = "TRANSACTION_RECEIVED"
    RISK_SCORE_GENERATED = "RISK_SCORE_GENERATED"
    INVESTIGATION_STARTED = "INVESTIGATION_STARTED"
    INVESTIGATION_READY = "INVESTIGATION_READY"
    AI_ASSESSMENT_GENERATED = "AI_ASSESSMENT_GENERATED"
    RESOLUTION_PREPARED = "RESOLUTION_PREPARED"
    CASE_STATUS_CHANGED = "CASE_STATUS_CHANGED"
    HUMAN_DECISION_RECORDED = "HUMAN_DECISION_RECORDED"
    AI_RECOMMENDATION_OVERRIDDEN = "AI_RECOMMENDATION_OVERRIDDEN"
    FINAL_OUTCOME_RECORDED = "FINAL_OUTCOME_RECORDED"
    FEEDBACK_SUBMITTED = "FEEDBACK_SUBMITTED"
    COPILOT_QUERY_COMPLETED = "COPILOT_QUERY_COMPLETED"
    RISK_PATTERN_DETECTED = "RISK_PATTERN_DETECTED"
    SYSTEM_HEALTH_CHANGED = "SYSTEM_HEALTH_CHANGED"


class ActorType(str, Enum):
    SYSTEM = "SYSTEM"
    AI = "AI"
    HUMAN = "HUMAN"


class EventSeverity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class EventEnvelope(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    event_timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    transaction_id: Optional[str] = None
    case_id: Optional[int] = None
    actor_type: str = ActorType.SYSTEM.value
    severity: str = EventSeverity.INFO.value
    payload: Dict[str, Any] = Field(default_factory=dict)
    correlation_id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()))

    model_config = {
        "json_schema_extra": {
            "example": {
                "event_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
                "event_type": "CASE_STATUS_CHANGED",
                "event_timestamp": "2026-09-01T10:30:00.000Z",
                "transaction_id": "DEMO-RS-004",
                "case_id": 4,
                "actor_type": "SYSTEM",
                "severity": "INFO",
                "payload": {
                    "previous_status": "INVESTIGATING",
                    "new_status": "REVIEW_READY"
                },
                "correlation_id": "5c9b7d2f-1a3b-4c5d-6e7f-8a9b0c1d2e3f"
            }
        }
    }
