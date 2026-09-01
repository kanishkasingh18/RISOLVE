from sqlalchemy.orm import Session
from datetime import datetime, timezone
import logging
from app.models.risk_case import RiskCase
from app.models.case_audit_event import CaseAuditEvent

from app.events.publisher import publish_event_sync
from app.events.schemas import EventType, EventSeverity

logger = logging.getLogger("risolve.cases")

VALID_TRANSITIONS = {
    "NEW": ["INVESTIGATING", "REVIEW_READY"],
    "INVESTIGATING": ["REVIEW_READY"],
    "REVIEW_READY": ["REVIEWED"],
    "REVIEWED": [],
}


def validate_case_transition(old_status: str, new_status: str) -> bool:
    """
    Strict state machine transition validator for RiskCase.
    Allowed flow: NEW -> INVESTIGATING -> REVIEW_READY -> REVIEWED.
    """
    if old_status == new_status:
        return True

    if old_status == "REVIEWED" and new_status != "REVIEWED":
        raise ValueError(f"Case status is REVIEWED and cannot be reset to '{new_status}'.")

    allowed = VALID_TRANSITIONS.get(old_status, [])
    if new_status not in allowed:
        raise ValueError(f"Invalid case status transition from '{old_status}' to '{new_status}'.")

    return True


def _log_case_audit(db: Session, case: RiskCase, event_type: str, actor_type: str, description: str):
    """Helper to log audit event without circular import."""
    event = CaseAuditEvent(
        case_id=case.id,
        transaction_id=case.transaction_id,
        event_type=event_type,
        actor_type=actor_type,
        description=description,
        event_timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(event)
    db.commit()


def get_or_create_case(db: Session, transaction_id: str) -> RiskCase:
    case = db.query(RiskCase).filter(RiskCase.transaction_id == transaction_id).first()
    if not case:
        try:
            case = RiskCase(transaction_id=transaction_id, status="NEW")
            db.add(case)
            db.commit()
            db.refresh(case)
            _log_case_audit(db, case, "CASE_CREATED", "SYSTEM", f"New risk case created for transaction {transaction_id}.")
            publish_event_sync(
                event_type=EventType.CASE_STATUS_CHANGED.value,
                transaction_id=transaction_id,
                case_id=case.id,
                actor_type="SYSTEM",
                severity=EventSeverity.INFO.value,
                payload={"previous_status": None, "new_status": "NEW"},
            )
        except Exception as err:
            db.rollback()
            logger.error(f"Error creating case for {transaction_id}: {err}")
            raise err
    return case


def update_case_status(db: Session, transaction_id: str, new_status: str) -> RiskCase:
    case = get_or_create_case(db, transaction_id)
    if case.status == new_status:
        return case

    # Handle idempotent investigation requests on already progressed cases
    if new_status in ["INVESTIGATING", "REVIEW_READY"] and case.status in ["REVIEW_READY", "REVIEWED"]:
        return case

    # Validate transition
    validate_case_transition(case.status, new_status)

    old_status = case.status
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    try:
        case.status = new_status
        if new_status == "INVESTIGATING":
            case.investigation_started_at = now
        elif new_status == "REVIEW_READY":
            if not case.investigation_started_at:
                case.investigation_started_at = now
            case.review_ready_at = now

        db.commit()
        db.refresh(case)

        # Audit & Event emission AFTER DB COMMIT
        if new_status == "INVESTIGATING":
            _log_case_audit(db, case, "INVESTIGATION_STARTED", "SYSTEM", f"Investigation initiated for transaction {transaction_id}.")
            publish_event_sync(
                event_type=EventType.INVESTIGATION_STARTED.value,
                transaction_id=transaction_id,
                case_id=case.id,
                actor_type="SYSTEM",
                severity=EventSeverity.INFO.value,
                payload={"queue_status": "INVESTIGATING"},
            )
        elif new_status == "REVIEW_READY":
            if old_status == "NEW":
                _log_case_audit(db, case, "INVESTIGATION_STARTED", "SYSTEM", f"Investigation initiated for transaction {transaction_id}.")
            _log_case_audit(db, case, "INVESTIGATION_READY", "SYSTEM", f"Investigation completed and ready for human review.")
            publish_event_sync(
                event_type=EventType.INVESTIGATION_READY.value,
                transaction_id=transaction_id,
                case_id=case.id,
                actor_type="SYSTEM",
                severity=EventSeverity.INFO.value,
                payload={"queue_status": "REVIEW_READY"},
            )

        publish_event_sync(
            event_type=EventType.CASE_STATUS_CHANGED.value,
            transaction_id=transaction_id,
            case_id=case.id,
            actor_type="SYSTEM",
            severity=EventSeverity.INFO.value,
            payload={"previous_status": old_status, "new_status": new_status},
        )
    except Exception as err:
        db.rollback()
        logger.error(f"Error updating status for {transaction_id}: {err}")
        raise err

    return case


def mark_case_reviewed(db: Session, transaction_id: str, note: str = None) -> RiskCase:
    case = get_or_create_case(db, transaction_id)
    if case.status == "REVIEWED" and (note is None or case.review_note == note):
        return case

    validate_case_transition(case.status, "REVIEWED")

    old_status = case.status
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    try:
        case.status = "REVIEWED"
        if note:
            case.review_note = note
        case.reviewed_at = now

        db.commit()
        db.refresh(case)

        _log_case_audit(db, case, "CASE_REVIEWED", "HUMAN", f"Case marked as reviewed. Note: {note or 'None'}.")
        publish_event_sync(
            event_type=EventType.CASE_STATUS_CHANGED.value,
            transaction_id=transaction_id,
            case_id=case.id,
            actor_type="HUMAN",
            severity=EventSeverity.INFO.value,
            payload={"previous_status": old_status, "new_status": "REVIEWED", "note": note},
        )
    except Exception as err:
        db.rollback()
        logger.error(f"Error marking case reviewed for {transaction_id}: {err}")
        raise err

    return case
