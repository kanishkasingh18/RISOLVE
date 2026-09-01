import os
import sys
import pytest
from fastapi.testclient import TestClient

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ["AI_PROVIDER"] = "mock"

from app.main import app
from app.database.session import SessionLocal, init_db
from app.models.risk_case import RiskCase
from app.models.case_audit_event import CaseAuditEvent
from app.models.transaction import Transaction
from app.services.risk_ops import (
    record_human_decision,
    record_final_outcome,
    record_feedback,
    get_case_audit_trail,
    calculate_risk_ops_analytics,
)
from app.schemas.risk_ops import HumanDecisionRequest, FeedbackRequest

client = TestClient(app)

# Ensure DB schema initialized for testing
init_db()


def test_human_decision_creation_aligned():
    """Verify human decision recording when aligned with AI recommendation."""
    db = SessionLocal()
    tx_id = "DEMO-RS-004"
    # AI recommendation for DEMO-RS-004 is MANUAL_REVIEW
    req = HumanDecisionRequest(
        human_decision="MANUAL_REVIEW",
        decision_reason="Conflicting evidence requires human review",
        reviewer_note="Reviewing transaction details",
    )
    case = record_human_decision(db, tx_id, req)
    dec = case.human_decision
    agree = case.ai_human_agreement
    override = case.override_reason
    st = case.status
    ts = case.decision_timestamp
    db.close()

    assert dec == "MANUAL_REVIEW"
    assert agree is True
    assert override is None
    assert st == "REVIEWED"
    assert ts is not None


def test_human_decision_override_requires_reason():
    """Attempting to override AI recommendation without override_reason must fail."""
    db = SessionLocal()
    tx_id = "DEMO-RS-004"
    # AI recommendation is MANUAL_REVIEW; human decision ALLOW is an override
    req = HumanDecisionRequest(
        human_decision="ALLOW",
        decision_reason="Customer looks trustworthy",
        override_reason=None,
    )
    with pytest.raises(ValueError, match="An override_reason is required"):
        record_human_decision(db, tx_id, req)
    db.close()


def test_human_decision_override_with_reason():
    """Recording an override with an override_reason must succeed and flag agreement=False."""
    db = SessionLocal()
    tx_id = "DEMO-RS-004"
    req = HumanDecisionRequest(
        human_decision="ALLOW",
        decision_reason="Customer has 300 days tenure and 0 disputes",
        override_reason="STRONG_TRUST_EVIDENCE",
    )
    case = record_human_decision(db, tx_id, req)
    dec = case.human_decision
    agree = case.ai_human_agreement
    override = case.override_reason
    st = case.status
    db.close()

    assert dec == "ALLOW"
    assert agree is False
    assert override == "STRONG_TRUST_EVIDENCE"
    assert st == "REVIEWED"


def test_final_outcome_recording():
    """Verify final outcome update."""
    db = SessionLocal()
    tx_id = "DEMO-RS-004"
    case = record_final_outcome(db, tx_id, "VERIFIED_LEGITIMATE")
    outcome = case.final_outcome
    db.close()

    assert outcome == "VERIFIED_LEGITIMATE"


def test_invalid_decision_or_outcome_raises():
    """Invalid enum values must raise ValueError."""
    db = SessionLocal()
    with pytest.raises(ValueError):
        record_human_decision(
            db, "DEMO-RS-001", HumanDecisionRequest(human_decision="INVALID_ACTION")
        )

    with pytest.raises(ValueError):
        record_final_outcome(db, "DEMO-RS-001", "INVALID_OUTCOME")
    db.close()


def test_audit_event_logging_and_ordering():
    """Audit events must be recorded and retrieved in chronological order."""
    db = SessionLocal()
    tx_id = "DEMO-RS-001"
    events = get_case_audit_trail(db, tx_id)

    assert len(events) >= 1
    # Check ordering
    for i in range(len(events) - 1):
        assert events[i].event_timestamp <= events[i + 1].event_timestamp
        assert events[i].id < events[i + 1].id
    db.close()


def test_feedback_persistence():
    """Verify feedback storage."""
    db = SessionLocal()
    tx_id = "DEMO-RS-001"
    req = FeedbackRequest(
        useful_evidence_types=["CUSTOMER_HISTORY", "SIMILAR_CASES"],
        ai_recommendation_useful="YES",
        feedback_note="Good recommendation context",
    )
    case = record_feedback(db, tx_id, req)
    useful = case.useful_evidence_types
    rec_useful = case.ai_recommendation_useful
    db.close()

    assert "CUSTOMER_HISTORY" in useful
    assert rec_useful == "YES"


def test_api_risk_ops_endpoints():
    """Test FastAPI endpoints for decision, outcome, audit, and analytics."""
    # 1. Decision via API (with override reason since CONFIRM_RISK overrides MANUAL_REVIEW)
    res = client.post(
        "/api/cases/DEMO-RS-002/decision",
        json={
            "human_decision": "CONFIRM_RISK",
            "decision_reason": "Multiple high severity anomalies",
            "override_reason": "INSUFFICIENT_RISK_EVIDENCE",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["human_decision"] == "CONFIRM_RISK"

    # 2. Outcome via API
    res_out = client.post(
        "/api/cases/DEMO-RS-002/outcome",
        json={"final_outcome": "CONFIRMED_RISK"},
    )
    assert res_out.status_code == 200
    assert res_out.json()["final_outcome"] == "CONFIRMED_RISK"

    # 3. Feedback via API
    res_fb = client.post(
        "/api/cases/DEMO-RS-002/feedback",
        json={
            "useful_evidence_types": ["AMOUNT_PATTERN", "VELOCITY_PATTERN"],
            "ai_recommendation_useful": "YES",
        },
    )
    assert res_fb.status_code == 200

    # 4. Audit trail via API
    res_audit = client.get("/api/cases/DEMO-RS-002/audit")
    assert res_audit.status_code == 200
    audit_data = res_audit.json()
    assert len(audit_data) > 0

    # 5. Analytics via API
    res_analytics = client.get("/api/risk-operations/analytics")
    assert res_analytics.status_code == 200
    analytics_data = res_analytics.json()
    assert "total_cases" in analytics_data
    assert "ai_human_agreement_rate" in analytics_data
    assert "potential_false_positives" in analytics_data


def test_analytics_false_positive_and_missed_risk_detection():
    """Verify false positive and missed risk analysis calculations."""
    db = SessionLocal()
    # DEMO-RS-004 has ML prob ~0.72. Set outcome to VERIFIED_LEGITIMATE -> potential false positive
    record_final_outcome(db, "DEMO-RS-004", "VERIFIED_LEGITIMATE")

    # DEMO-RS-003 has ML prob ~0.00. Set outcome to CONFIRMED_RISK -> potential missed risk
    record_final_outcome(db, "DEMO-RS-003", "CONFIRMED_RISK")

    analytics = calculate_risk_ops_analytics(db)
    db.close()

    assert analytics.potential_false_positives_count >= 1
    fp_ids = [c.transaction_id for c in analytics.potential_false_positives]
    assert "DEMO-RS-004" in fp_ids

    assert analytics.potential_missed_risk_count >= 1
    mr_ids = [c.transaction_id for c in analytics.potential_missed_risk]
    assert "DEMO-RS-003" in mr_ids


def test_demo_rs_004_full_hero_case_workflow():
    """
    Primary demonstration case workflow:
    DEMO-RS-004 has high ML risk (82%), HIGH priority, but conflicting trust evidence.
    Demonstrate that human review decision and outcome remain separate from ML probability.
    """
    db = SessionLocal()
    tx_id = "DEMO-RS-004"

    from app.services.risk_scoring import risk_scoring_service
    tx = db.query(Transaction).filter(Transaction.transaction_id == tx_id).first()
    prob_before = risk_scoring_service.predict_transaction(tx)["risk_probability"]

    # 1. Record Human Decision: ALLOW (override AI)
    req_dec = HumanDecisionRequest(
        human_decision="ALLOW",
        decision_reason="Customer is verified long-term user",
        override_reason="STRONG_TRUST_EVIDENCE",
    )
    case_dec = record_human_decision(db, tx_id, req_dec)
    assert case_dec.human_decision == "ALLOW"
    assert case_dec.ai_human_agreement is False

    # 2. Record Final Outcome: VERIFIED_LEGITIMATE
    case_out = record_final_outcome(db, tx_id, "VERIFIED_LEGITIMATE")
    assert case_out.final_outcome == "VERIFIED_LEGITIMATE"

    # 3. Record Feedback
    req_fb = FeedbackRequest(
        useful_evidence_types=["CUSTOMER_HISTORY", "SIMILAR_CASES"],
        ai_recommendation_useful="PARTIALLY",
    )
    case_fb = record_feedback(db, tx_id, req_fb)
    assert case_fb.ai_recommendation_useful == "PARTIALLY"

    # 4. Verify Audit Trail contains all sequence events
    events = get_case_audit_trail(db, tx_id)
    event_types = [e.event_type for e in events]
    assert "HUMAN_DECISION_RECORDED" in event_types
    assert "AI_RECOMMENDATION_OVERRIDDEN" in event_types
    assert "FINAL_OUTCOME_RECORDED" in event_types
    assert "FEEDBACK_SUBMITTED" in event_types

    # 5. Assert ML risk probability remains strictly unchanged before vs after workflow
    prob_after = risk_scoring_service.predict_transaction(tx)["risk_probability"]
    assert prob_after == prob_before

    db.close()


def test_hold_for_evidence_decision_and_ratings():
    """Verify HOLD_FOR_EVIDENCE decision, VERY_USEFUL ratings, and evidence categories."""
    db = SessionLocal()
    tx_id = "DEMO-RS-005"
    
    # 1. HOLD_FOR_EVIDENCE decision
    req_dec = HumanDecisionRequest(
        human_decision="HOLD_FOR_EVIDENCE",
        decision_reason="Holding for additional merchant delivery context",
        override_reason=None,
    )
    case_dec = record_human_decision(db, tx_id, req_dec)
    dec = case_dec.human_decision
    st = case_dec.status
    db.close()

    assert dec == "HOLD_FOR_EVIDENCE"
    assert st == "REVIEWED"

    # 2. Feedback with VERY_USEFUL and evidence categories
    db = SessionLocal()
    req_fb = FeedbackRequest(
        useful_evidence_types=["Transaction History", "Customer History", "Behavioral History"],
        ai_recommendation_useful="VERY_USEFUL",
        feedback_note="Detailed history context was extremely helpful",
    )
    case_fb = record_feedback(db, tx_id, req_fb)
    useful = case_fb.useful_evidence_types
    rec_useful = case_fb.ai_recommendation_useful
    db.close()

    assert "Customer History" in useful
    assert rec_useful == "VERY_USEFUL"

