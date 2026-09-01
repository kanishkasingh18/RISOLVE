import pytest
import os
import sys
from fastapi.testclient import TestClient

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.main import app
from app.database.session import init_db, SessionLocal
from app.models.risk_case import RiskCase

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    init_db()
    db = SessionLocal()
    c = db.query(RiskCase).filter(RiskCase.transaction_id == "DEMO-RS-004").first()
    if c:
        c.human_decision = None
        c.decision_reason = None
        c.status = "NEW"
        db.commit()
    db.close()
    yield

def test_full_hero_case_e2e_journey():
    """
    End-to-End integration test covering the complete product lifecycle for hero case DEMO-RS-004:
    Liveness/Readiness -> Login -> Queue -> Evidence -> Reasoning -> Resolution -> 
    Intelligence -> Decision Override -> Final Outcome -> Feedback -> Audit -> Copilot -> Analytics.
    """
    # Step 1: Check Liveness and Readiness
    res_health = client.get("/api/health")
    assert res_health.status_code == 200
    assert res_health.json()["status"] == "healthy"

    res_ready = client.get("/api/ready")
    assert res_ready.status_code == 200
    assert res_ready.json()["status"] in ("ready", "degraded")
    assert "components" in res_ready.json()

    # Step 2: Authenticate Analyst User
    login_res = client.post("/api/auth/login", json={"username": "analyst", "password": "analyst123"})
    assert login_res.status_code == 200
    auth_data = login_res.json()
    token = auth_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify Request Correlation ID header presence
    assert "X-Request-ID" in login_res.headers

    # Step 3: Fetch Transaction Queue
    tx_res = client.get("/api/transactions/", headers=headers)
    assert tx_res.status_code == 200
    txs = tx_res.json()
    hero_tx = next((t for t in txs if t["transaction_id"] == "DEMO-RS-004"), None)
    assert hero_tx is not None
    assert hero_tx["ml_risk_probability"] == 0.78

    # Step 4: Evidence Investigation
    inv_res = client.get("/api/investigations/DEMO-RS-004", headers=headers)
    assert inv_res.status_code == 200
    inv_data = inv_res.json()
    assert "risk_evidence" in inv_data
    assert "trust_evidence" in inv_data

    # Step 5: AI Risk Reasoning
    reason_res = client.get("/api/reasoning/DEMO-RS-004", headers=headers)
    assert reason_res.status_code == 200
    reason_data = reason_res.json()
    assert "overall_assessment" in reason_data
    assert "recommended_next_step" in reason_data
    assert "decision_basis" in reason_data
    assert reason_data["recommended_next_step"] == "MANUAL_REVIEW"

    # Step 6: Risk Resolution Guidance
    res_plan = client.get("/api/resolution/DEMO-RS-004", headers=headers)
    assert res_plan.status_code == 200
    res_plan_data = res_plan.json()
    assert "recommended_action" in res_plan_data
    assert "merchant_action" in res_plan_data

    # Step 7: Case Intelligence Scoring
    intel_res = client.get("/api/case-intelligence/DEMO-RS-004", headers=headers)
    assert intel_res.status_code == 200
    assert "case_priority_score" in intel_res.json()

    # Step 8: Start Investigation
    start_inv = client.post("/api/cases/DEMO-RS-004/investigate", headers=headers)
    assert start_inv.status_code == 200

    # Step 9: Record Human Decision with Override Reason
    decision_payload = {
        "human_decision": "ALLOW",
        "decision_reason": "Long term tenure customer with verified historical clean pattern",
        "override_reason": "STRONG_TRUST_EVIDENCE",
    }
    dec_res = client.post("/api/cases/DEMO-RS-004/decision", json=decision_payload, headers=headers)
    assert dec_res.status_code == 200
    assert dec_res.json()["human_decision"] == "ALLOW"
    assert dec_res.json()["reviewer_id"] == "analyst"  # Server-derived identity

    # Step 10: Record Final Outcome Verdict
    outcome_payload = {"final_outcome": "VERIFIED_LEGITIMATE"}
    out_res = client.post("/api/cases/DEMO-RS-004/outcome", json=outcome_payload, headers=headers)
    assert out_res.status_code == 200
    assert out_res.json()["final_outcome"] == "VERIFIED_LEGITIMATE"

    # Step 11: Submit Reviewer Feedback
    feedback_payload = {
        "ai_recommendation_useful": "VERY_USEFUL",
        "useful_evidence_types": ["Customer History", "Trust Evidence"],
    }
    fb_res = client.post("/api/cases/DEMO-RS-004/feedback", json=feedback_payload, headers=headers)
    assert fb_res.status_code == 200

    # Step 12: Inspect Append-Only Audit Trail
    audit_res = client.get("/api/cases/DEMO-RS-004/audit", headers=headers)
    assert audit_res.status_code == 200
    audit_events = audit_res.json()
    assert len(audit_events) >= 3
    event_types = [e["event_type"] for e in audit_events]
    assert "HUMAN_DECISION_RECORDED" in event_types
    assert "FINAL_OUTCOME_RECORDED" in event_types

    # Step 13: Grounded AI Risk Copilot Q&A
    copilot_res = client.post("/api/copilot/DEMO-RS-004/ask", json={"question": "Why did AI recommend manual review?"}, headers=headers)
    assert copilot_res.status_code == 200
    copilot_data = copilot_res.json()
    assert "answer" in copilot_data
    assert "cited_evidence" in copilot_data
    assert "disclaimer" in copilot_data

    # Step 14: Manager Analytics (using Manager Token)
    mgr_login = client.post("/api/auth/login", json={"username": "manager", "password": "manager123"}).json()
    mgr_headers = {"Authorization": f"Bearer {mgr_login['access_token']}"}

    ops_res = client.get("/api/risk-operations/analytics", headers=mgr_headers)
    assert ops_res.status_code == 200
    assert "total_cases" in ops_res.json()

    intel_overview = client.get("/api/risk-intelligence/overview", headers=mgr_headers)
    assert intel_overview.status_code == 200
    assert "flagged_transactions" in intel_overview.json()
    assert "avg_ml_risk_prob" in intel_overview.json()

    # Step 15: Verify Hero Case ML Risk Probability & Decision Persistence
    db = SessionLocal()
    try:
        case_db = db.query(RiskCase).filter(RiskCase.transaction_id == "DEMO-RS-004").first()
        db.refresh(case_db)
        assert case_db is not None
        assert case_db.human_decision == "ALLOW"
    finally:
        db.close()
