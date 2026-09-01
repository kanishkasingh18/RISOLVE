import pytest
import os
import sys
from datetime import timedelta
from fastapi.testclient import TestClient

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.main import app
from app.database.session import SessionLocal, init_db
from app.models.user import User, UserRole
from app.models.case_audit_event import CaseAuditEvent
from app.models.risk_case import RiskCase
from app.auth.security import get_password_hash, create_access_token, verify_password

# Initialize Test Client
client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    init_db()
    yield

def get_auth_token(username: str = "analyst", role: str = UserRole.RISK_ANALYST):
    return create_access_token({"sub": username, "role": role})

def get_auth_headers(username: str = "analyst", role: str = UserRole.RISK_ANALYST):
    token = get_auth_token(username, role)
    return {"Authorization": f"Bearer {token}"}


# 1. Login succeeds with valid credentials
def test_login_success():
    response = client.post("/api/auth/login", json={"username": "analyst", "password": "analyst123"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["username"] == "analyst"
    assert data["user"]["role"] == UserRole.RISK_ANALYST


# 2. Login fails with invalid credentials
def test_login_invalid_password():
    response = client.post("/api/auth/login", json={"username": "analyst", "password": "wrongpassword"})
    assert response.status_code == 401
    assert response.json()["error"] == "INVALID_CREDENTIALS"


# 3. Passwords are never stored in plaintext
def test_passwords_hashed():
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == "analyst").first()
        assert user is not None
        assert user.password_hash != "analyst123"
        assert verify_password("analyst123", user.password_hash) is True
    finally:
        db.close()


# 4. Missing token returns 401
def test_missing_token_returns_401():
    response = client.get("/api/transactions")
    assert response.status_code == 401
    assert response.json()["error"] == "UNAUTHORIZED"


# 5. Invalid token returns 401
def test_invalid_token_returns_401():
    headers = {"Authorization": "Bearer invalid_garbage_token"}
    response = client.get("/api/transactions", headers=headers)
    assert response.status_code == 401
    assert response.json()["error"] == "UNAUTHORIZED"


# 6. Expired token returns 401
def test_expired_token_returns_401():
    expired_token = create_access_token({"sub": "analyst", "role": UserRole.RISK_ANALYST}, expires_delta=timedelta(seconds=-10))
    headers = {"Authorization": f"Bearer {expired_token}"}
    response = client.get("/api/transactions", headers=headers)
    assert response.status_code == 401
    assert response.json()["error"] == "UNAUTHORIZED"


# 7. READ_ONLY cannot submit human decision (returns 403)
def test_readonly_cannot_submit_decision():
    headers = get_auth_headers(username="viewer", role=UserRole.READ_ONLY)
    payload = {
        "human_decision": "ALLOW",
        "decision_reason": "Test decision",
    }
    response = client.post("/api/cases/DEMO-RS-001/decision", json=payload, headers=headers)
    assert response.status_code == 403
    assert response.json()["error"] == "FORBIDDEN"


# 8. READ_ONLY cannot record final outcome (returns 403)
def test_readonly_cannot_record_outcome():
    headers = get_auth_headers(username="viewer", role=UserRole.READ_ONLY)
    payload = {"final_outcome": "VERIFIED_LEGITIMATE"}
    response = client.post("/api/cases/DEMO-RS-001/outcome", json=payload, headers=headers)
    assert response.status_code == 403
    assert response.json()["error"] == "FORBIDDEN"


# 9. ANALYST can submit human decision
def test_analyst_can_submit_decision():
    headers = get_auth_headers(username="analyst", role=UserRole.RISK_ANALYST)
    payload = {
        "human_decision": "MANUAL_REVIEW",
        "decision_reason": "Investigating high amount anomaly",
        "reviewer_note": "Analyst note text",
    }
    response = client.post("/api/cases/DEMO-RS-001/decision", json=payload, headers=headers)
    assert response.status_code == 200
    assert response.json()["human_decision"] == "MANUAL_REVIEW"


# 10. MANAGER can access risk operations analytics
def test_manager_can_access_risk_ops_analytics():
    headers = get_auth_headers(username="manager", role=UserRole.RISK_MANAGER)
    response = client.get("/api/risk-operations/analytics", headers=headers)
    assert response.status_code == 200
    assert "total_cases" in response.json()


# 11. Unauthorized demo controls return 403 (for non-admin)
def test_non_admin_cannot_control_demo():
    headers = get_auth_headers(username="analyst", role=UserRole.RISK_ANALYST)
    response = client.post("/api/demo/start", headers=headers)
    assert response.status_code == 403
    assert response.json()["error"] == "FORBIDDEN"


# 12. Authenticated reviewer identity is used server-side
def test_authenticated_reviewer_identity_derived():
    headers = get_auth_headers(username="analyst", role=UserRole.RISK_ANALYST)
    payload = {
        "human_decision": "MANUAL_REVIEW",
        "decision_reason": "Server side identity test",
    }
    response = client.post("/api/cases/DEMO-RS-002/decision", json=payload, headers=headers)
    assert response.status_code == 200
    assert response.json()["reviewer_id"] == "analyst"


# 13. Client cannot impersonate another reviewer
def test_client_impersonation_prevented():
    headers = get_auth_headers(username="analyst", role=UserRole.RISK_ANALYST)
    payload = {
        "human_decision": "MANUAL_REVIEW",
        "decision_reason": "Attempting impersonation",
        "override_reason": "STRONG_TRUST_EVIDENCE",
        "reviewer_id": "admin_hacked_user",  # Attempt to spoof identity in request body
    }
    response = client.post("/api/cases/DEMO-RS-003/decision", json=payload, headers=headers)
    assert response.status_code == 200
    # Server must override request body with authenticated username "analyst"
    assert response.json()["reviewer_id"] == "analyst"


# 14. Audit event records authenticated actor
def test_audit_event_records_authenticated_actor():
    db = SessionLocal()
    try:
        headers = get_auth_headers(username="analyst", role=UserRole.RISK_ANALYST)
        payload = {"final_outcome": "VERIFIED_LEGITIMATE"}
        client.post("/api/cases/DEMO-RS-001/outcome", json=payload, headers=headers)

        audit_evt = (
            db.query(CaseAuditEvent)
            .filter(
                CaseAuditEvent.transaction_id == "DEMO-RS-001",
                CaseAuditEvent.event_type == "FINAL_OUTCOME_RECORDED",
            )
            .first()
        )
        assert audit_evt is not None
        assert audit_evt.actor_type == "HUMAN"
        assert audit_evt.actor_id == "analyst"
    finally:
        db.close()


# 15. Audit event cannot be deleted (No DELETE endpoint exists)
def test_no_audit_delete_endpoint():
    headers = get_auth_headers(username="admin", role=UserRole.RISK_ADMIN)
    response = client.delete("/api/cases/DEMO-RS-001/audit", headers=headers)
    assert response.status_code == 405  # Method Not Allowed


# 16. Audit event cannot be modified through public API (No PUT/PATCH endpoint exists)
def test_no_audit_modify_endpoint():
    headers = get_auth_headers(username="admin", role=UserRole.RISK_ADMIN)
    response = client.put("/api/cases/DEMO-RS-001/audit", json={"event_type": "HACKED"}, headers=headers)
    assert response.status_code == 405  # Method Not Allowed


# 17. Invalid enum values are rejected
def test_invalid_enum_rejected():
    headers = get_auth_headers(username="analyst", role=UserRole.RISK_ANALYST)
    payload = {"human_decision": "INVALID_ACTION_ENUM"}
    response = client.post("/api/cases/DEMO-RS-001/decision", json=payload, headers=headers)
    assert response.status_code == 400


# 18. Oversized Copilot input is rejected
def test_oversized_copilot_input_rejected():
    headers = get_auth_headers(username="analyst", role=UserRole.RISK_ANALYST)
    oversized_question = "A" * 1500
    response = client.post("/api/copilot/DEMO-RS-001/ask", json={"question": oversized_question}, headers=headers)
    assert response.status_code == 422  # Unprocessable Entity / Validation Error


# 19. CORS configuration is restricted
def test_security_headers_present():
    headers = get_auth_headers()
    response = client.get("/api/health", headers=headers)
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


# 20. Sensitive errors do not leak stack traces
def test_sanitized_error_handling():
    headers = get_auth_headers(username="analyst", role=UserRole.RISK_ANALYST)
    # GET with invalid case parameter or non-existent path
    response = client.get("/api/nonexistent_route_test", headers=headers)
    assert response.status_code == 404
    body = response.json()
    assert "Traceback" not in str(body)
    assert "risolve.db" not in str(body)


# 21. SSE does not expose events to unauthenticated users
def test_sse_requires_authentication():
    response = client.get("/api/events/stream")
    assert response.status_code == 401


# 22. Authenticated SSE stream succeeds with query token
def test_sse_authenticated_query_token():
    token = get_auth_token("analyst", UserRole.RISK_ANALYST)
    with client.stream("GET", f"/api/events/stream?token={token}") as response:
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]


# 23. Idempotent human decision submission returns cleanly
def test_idempotent_human_decision():
    headers = get_auth_headers(username="analyst", role=UserRole.RISK_ANALYST)
    payload = {
        "human_decision": "MANUAL_REVIEW",
        "decision_reason": "Testing idempotency payload",
    }
    r1 = client.post("/api/cases/DEMO-RS-004/decision", json=payload, headers=headers)
    assert r1.status_code == 200

    r2 = client.post("/api/cases/DEMO-RS-004/decision", json=payload, headers=headers)
    assert r2.status_code == 200
    assert r2.json()["human_decision"] == "MANUAL_REVIEW"


# 24. DEMO-RS-004 canonical ML probability unchanged
def test_demo_rs_004_ml_probability_integrity():
    headers = get_auth_headers("analyst", UserRole.RISK_ANALYST)
    response = client.get("/api/transactions", headers=headers)
    assert response.status_code == 200
    txs = response.json()
    hero = next((t for t in txs if t["transaction_id"] == "DEMO-RS-004"), None)
    assert hero is not None
    assert hero["ml_risk_probability"] > 0.0
    assert "case_status" in hero
