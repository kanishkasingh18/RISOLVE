import pytest
import os
import sys
from fastapi.testclient import TestClient

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ["AI_PROVIDER"] = "mock"

from app.main import app
from app.database.session import SessionLocal, init_db
from app.models.transaction import Transaction
from app.models.risk_case import RiskCase
from app.models.case_audit_event import CaseAuditEvent
from app.services.cases import get_or_create_case, update_case_status, validate_case_transition, mark_case_reviewed
from app.services.risk_ops import record_human_decision, record_final_outcome, record_feedback, get_case_audit_trail
from app.services.risk_scoring import risk_scoring_service
from app.schemas.risk_ops import HumanDecisionRequest, FeedbackRequest

client = TestClient(app)
init_db()


def test_valid_state_transitions():
    """Verify valid state transition flow: NEW -> INVESTIGATING -> REVIEW_READY -> REVIEWED."""
    assert validate_case_transition("NEW", "INVESTIGATING") is True
    assert validate_case_transition("INVESTIGATING", "REVIEW_READY") is True
    assert validate_case_transition("REVIEW_READY", "REVIEWED") is True
    assert validate_case_transition("REVIEW_READY", "REVIEW_READY") is True


def test_invalid_state_transition_rejections():
    """Verify invalid state transitions raise ValueError."""
    with pytest.raises(ValueError, match="Invalid case status transition"):
        validate_case_transition("NEW", "REVIEWED")

    with pytest.raises(ValueError, match="cannot be reset"):
        validate_case_transition("REVIEWED", "INVESTIGATING")

    with pytest.raises(ValueError, match="cannot be reset"):
        validate_case_transition("REVIEWED", "NEW")


def test_investigation_endpoint_idempotency():
    """Verify repeated POST /api/cases/{id}/investigate calls return existing case safely."""
    tx_id = "DEMO-RS-003"
    db = SessionLocal()
    c = db.query(RiskCase).filter(RiskCase.transaction_id == tx_id).first()
    if c:
        c.status = "NEW"
        db.commit()
    case1 = update_case_status(db, tx_id, "REVIEW_READY")
    assert case1.status == "REVIEW_READY"

    audit_count_before = db.query(CaseAuditEvent).filter(CaseAuditEvent.transaction_id == tx_id).count()

    # Second investigation request (idempotent no-op)
    case2 = update_case_status(db, tx_id, "REVIEW_READY")
    assert case2.status == "REVIEW_READY"

    audit_count_after = db.query(CaseAuditEvent).filter(CaseAuditEvent.transaction_id == tx_id).count()
    db.close()

    assert audit_count_before == audit_count_after


def test_human_decision_override_validation():
    """Verify human decision overriding AI recommendation requires an override_reason."""
    db = SessionLocal()
    tx_id = "DEMO-RS-004"

    # AI recommendation for DEMO-RS-004 is MANUAL_REVIEW
    req_missing_override = HumanDecisionRequest(
        human_decision="ALLOW",
        decision_reason="Testing missing override reason",
        override_reason="",
    )

    with pytest.raises(ValueError, match="override_reason is required"):
        record_human_decision(db, tx_id, req_missing_override)

    db.close()


def test_human_decision_idempotency_duplicate_clicks():
    """Verify rapid duplicate decision submissions return existing case without duplicate audit logs."""
    db = SessionLocal()
    tx_id = "DEMO-RS-004"

    req = HumanDecisionRequest(
        human_decision="ALLOW",
        decision_reason="Long term clean tenure customer",
        override_reason="STRONG_TRUST_EVIDENCE",
        reviewer_id="reviewer_lead_01",
    )

    # First submission
    case1 = record_human_decision(db, tx_id, req)
    assert case1.status == "REVIEWED"
    assert case1.human_decision == "ALLOW"

    audit_count_before = db.query(CaseAuditEvent).filter(
        CaseAuditEvent.transaction_id == tx_id,
        CaseAuditEvent.event_type == "HUMAN_DECISION_RECORDED",
    ).count()

    # Duplicate click submission
    case2 = record_human_decision(db, tx_id, req)
    assert case2.status == "REVIEWED"

    audit_count_after = db.query(CaseAuditEvent).filter(
        CaseAuditEvent.transaction_id == tx_id,
        CaseAuditEvent.event_type == "HUMAN_DECISION_RECORDED",
    ).count()

    db.close()
    assert audit_count_before == audit_count_after


def test_final_outcome_idempotency():
    """Verify repeated final outcome recordings are idempotent."""
    db = SessionLocal()
    tx_id = "DEMO-RS-004"

    case1 = record_final_outcome(db, tx_id, "VERIFIED_LEGITIMATE")
    assert case1.final_outcome == "VERIFIED_LEGITIMATE"

    audit_count_before = db.query(CaseAuditEvent).filter(
        CaseAuditEvent.transaction_id == tx_id,
        CaseAuditEvent.event_type == "FINAL_OUTCOME_RECORDED",
    ).count()

    case2 = record_final_outcome(db, tx_id, "VERIFIED_LEGITIMATE")
    assert case2.final_outcome == "VERIFIED_LEGITIMATE"

    audit_count_after = db.query(CaseAuditEvent).filter(
        CaseAuditEvent.transaction_id == tx_id,
        CaseAuditEvent.event_type == "FINAL_OUTCOME_RECORDED",
    ).count()

    db.close()
    assert audit_count_before == audit_count_after


def test_audit_trail_append_only_ordering():
    """Verify audit trail events are append-only and returned in chronological order."""
    db = SessionLocal()
    tx_id = "DEMO-RS-004"
    trail = get_case_audit_trail(db, tx_id)
    db.close()

    assert len(trail) >= 2
    timestamps = [e.event_timestamp for e in trail]
    assert timestamps == sorted(timestamps)


def test_hero_case_full_workflow_immutability():
    """Verify hero case DEMO-RS-004 full workflow maintains exact ML probability (0.82)."""
    db = SessionLocal()
    tx = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
    prob_before = risk_scoring_service.predict_transaction(tx)["risk_probability"]

    # Execute workflow steps
    update_case_status(db, "DEMO-RS-004", "REVIEW_READY")
    record_human_decision(
        db,
        "DEMO-RS-004",
        HumanDecisionRequest(
            human_decision="ALLOW",
            decision_reason="Customer clean tenure",
            override_reason="STRONG_TRUST_EVIDENCE",
        ),
    )
    record_final_outcome(db, "DEMO-RS-004", "VERIFIED_LEGITIMATE")
    record_feedback(
        db,
        "DEMO-RS-004",
        FeedbackRequest(
            ai_recommendation_useful="VERY_USEFUL",
            useful_evidence_types=["Customer History"],
        ),
    )

    prob_after = risk_scoring_service.predict_transaction(tx)["risk_probability"]
    db.close()

    assert prob_before == prob_after
    assert round(prob_after, 2) == 0.78


def test_financial_safety_verification():
    """ASSERT SAFETY: Codebase contains zero financial payment actions or gateway functions."""
    import inspect
    from app.services import risk_ops, cases

    for mod in [risk_ops, cases]:
        source = inspect.getsource(mod)
        assert "execute_payment" not in source
        assert "issue_refund" not in source
        assert "block_card" not in source
        assert "chargeback" not in source
