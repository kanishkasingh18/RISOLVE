import os
import sys
import pytest
from fastapi.testclient import TestClient

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ["AI_PROVIDER"] = "mock"

from app.main import app
from app.database.session import SessionLocal, init_db
from app.models.transaction import Transaction
from app.models.risk_case import RiskCase
from app.services.risk_scoring import risk_scoring_service
from app.services.investigation import build_investigation_case
from app.services.risk_reasoning import reason_about_case
from app.services.resolution import build_resolution_plan
from app.services.cases import get_or_create_case, update_case_status
from app.schemas.risk_ops import HumanDecisionRequest, FinalOutcomeRequest, FeedbackRequest
from app.services.risk_ops import record_human_decision, record_final_outcome, record_feedback, get_case_audit_trail
from app.services.copilot import answer_copilot_question

client = TestClient(app)
init_db()


def test_hero_case_demo_rs_004_end_to_end_workflow():
    """
    Automated integration test for Hero Case DEMO-RS-004.
    Validates complete 14-step workflow:
    1. Transaction retrieval
    2. ML probability retrieval
    3. Investigation case building
    4. Conflicting evidence detection
    5. AI reasoning generation
    6. Resolution plan generation
    7. Case lifecycle status transitions
    8. Human decision recording (ALLOW with override reason)
    9. Final outcome recording (VERIFIED_LEGITIMATE)
    10. Reviewer feedback recording
    11. Chronological audit event logging
    12. Grounded Copilot Q&A
    13. Risk intelligence integration
    14. ML Probability Immutability Assertion (prob_before == prob_after)
    """
    db = SessionLocal()

    # Step 1: Transaction Retrieval
    tx = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
    assert tx is not None
    assert tx.transaction_id == "DEMO-RS-004"

    # Step 2: ML Probability Retrieval & Baseline Recording
    pred = risk_scoring_service.predict_transaction(tx)
    ml_prob_initial = pred["risk_probability"]
    assert round(ml_prob_initial, 2) == 0.78

    # Step 3: Investigation Case Building
    inv = build_investigation_case(db, "DEMO-RS-004")
    assert inv.transaction_id == "DEMO-RS-004"
    assert len(inv.risk_evidence) > 0
    assert len(inv.trust_evidence) > 0

    # Step 4: Conflicting Evidence Detection
    assert inv.conflicting_evidence is True

    # Step 5: AI Risk Reasoning Generation
    reasoning = reason_about_case(inv)
    assert reasoning.recommended_next_step == "MANUAL_REVIEW"

    # Step 6: Resolution Plan Generation
    plan = build_resolution_plan(db, "DEMO-RS-004")
    assert plan.recommended_action == "MANUAL_REVIEW"

    # Step 7: Case Lifecycle Status Transition
    case = get_or_create_case(db, "DEMO-RS-004")
    update_case_status(db, "DEMO-RS-004", "REVIEW_READY")

    # Step 8: Human Decision Recording (ALLOW with mandatory override reason)
    dec_res = record_human_decision(
        db,
        "DEMO-RS-004",
        HumanDecisionRequest(
            human_decision="ALLOW",
            decision_reason="Customer has over 300 days of clean tenure and zero historical disputes.",
            override_reason="STRONG_TRUST_EVIDENCE",
            reviewer_id="reviewer_lead_01",
        )
    )
    assert dec_res.human_decision == "ALLOW"
    assert dec_res.ai_human_agreement is False

    # Step 9: Final Outcome Recording
    out_res = record_final_outcome(
        db,
        "DEMO-RS-004",
        final_outcome="VERIFIED_LEGITIMATE",
    )
    assert out_res.final_outcome == "VERIFIED_LEGITIMATE"

    # Step 10: Reviewer Feedback Recording
    fb_res = record_feedback(
        db,
        "DEMO-RS-004",
        FeedbackRequest(
            ai_recommendation_useful="VERY_USEFUL",
            useful_evidence_types=["Customer History", "Behavioral History"],
            notes="High ML score was correctly counterbalanced by trust tenure evidence.",
        )
    )
    assert fb_res.ai_recommendation_useful == "VERY_USEFUL"

    # Step 11: Chronological Audit Trail Verification
    audit_trail = get_case_audit_trail(db, "DEMO-RS-004")
    assert len(audit_trail) >= 3
    actors = [getattr(a, "actor_type", str(a.get("actor_type", ""))) if isinstance(a, dict) else a.actor_type for a in audit_trail]
    assert "SYSTEM" in actors or "AI" in actors or "HUMAN" in actors

    # Step 12: Grounded Copilot Q&A
    copilot_res = answer_copilot_question(
        db, "DEMO-RS-004", "Why shouldn't I automatically block this payment?"
    )
    assert copilot_res.answer is not None
    assert len(copilot_res.cited_evidence) > 0

    # Step 13: Risk Intelligence Endpoint Integration Test
    res_intel = client.get("/api/risk-intelligence/overview")
    assert res_intel.status_code == 200

    # Step 14: ML Probability Immutability Assertion
    pred_final = risk_scoring_service.predict_transaction(tx)
    ml_prob_final = pred_final["risk_probability"]

    db.close()

    assert ml_prob_initial == ml_prob_final
    assert round(ml_prob_final, 2) == 0.78
