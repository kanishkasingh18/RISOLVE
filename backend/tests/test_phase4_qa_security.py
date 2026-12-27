import os
import sys
import logging
import pytest
from fastapi.testclient import TestClient

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.core.config import Settings
from app.core.logging import SensitiveDataFilter
from app.database.session import init_db, SessionLocal
from app.auth.security import create_access_token
from app.auth.dependencies import get_current_user
from app.models.user import UserRole
from app.models.case_audit_event import CaseAuditEvent

client = TestClient(app)


def _headers(username="analyst", role=UserRole.RISK_ANALYST):
    token = create_access_token({"sub": username, "role": role})
    return {"Authorization": f"Bearer {token}"}


def test_production_rejects_wildcard_cors():
    with pytest.raises(ValueError, match="RISOLVE_ALLOWED_ORIGINS"):
        Settings(
            RISOLVE_ENV="production",
            RISOLVE_AUTH_MODE="production",
            RISOLVE_AUTH_SECRET="a" * 40,
            RISOLVE_ALLOWED_ORIGINS="*",
        ).validate_configuration()


def test_invalid_transaction_ids_return_404_or_400():
    init_db()
    hdr = _headers()
    assert client.get("/api/investigations/NONEXISTENT-999", headers=hdr).status_code == 404
    assert client.get("/api/reasoning/NONEXISTENT-999", headers=hdr).status_code == 404
    assert client.get("/api/resolution/NONEXISTENT-999", headers=hdr).status_code == 404
    assert client.get("/api/case-intelligence/NONEXISTENT-999", headers=hdr).status_code == 404
    assert client.post("/api/copilot/NONEXISTENT-999/ask", headers=hdr, json={"question": "Why?"}).status_code == 400


def test_duplicate_decision_submission_is_idempotent():
    init_db()
    hdr = _headers("analyst", UserRole.RISK_ANALYST)
    tx_id = "DEMO-RS-003"
    client.post(f"/api/cases/{tx_id}/investigate", headers=hdr)

    payload = {
        "human_decision": "ALLOW",
        "decision_reason": "Idempotency check",
        "override_reason": "STRONG_TRUST_EVIDENCE",
    }
    r1 = client.post(f"/api/cases/{tx_id}/decision", headers=hdr, json=payload)
    assert r1.status_code == 200

    db = SessionLocal()
    try:
        count_after_1 = (
            db.query(CaseAuditEvent)
            .filter(CaseAuditEvent.transaction_id == tx_id, CaseAuditEvent.event_type == "HUMAN_DECISION_RECORDED")
            .count()
        )
    finally:
        db.close()

    r2 = client.post(f"/api/cases/{tx_id}/decision", headers=hdr, json=payload)
    assert r2.status_code == 200

    db = SessionLocal()
    try:
        count_after_2 = (
            db.query(CaseAuditEvent)
            .filter(CaseAuditEvent.transaction_id == tx_id, CaseAuditEvent.event_type == "HUMAN_DECISION_RECORDED")
            .count()
        )
    finally:
        db.close()

    assert count_after_2 == count_after_1


def test_all_supported_decision_types_and_invalid_rejected():
    init_db()
    hdr = _headers("analyst", UserRole.RISK_ANALYST)
    tx_id = "DEMO-RS-005"

    bad = client.post(
        f"/api/cases/{tx_id}/decision",
        headers=hdr,
        json={"human_decision": "INVALID_ACTION", "decision_reason": "bad"},
    )
    assert bad.status_code == 400

    for decision in ("ALLOW", "REQUEST_VERIFICATION", "MANUAL_REVIEW", "HOLD_FOR_EVIDENCE", "ESCALATE", "CONFIRM_RISK"):
        res = client.post(
            f"/api/cases/{tx_id}/decision",
            headers=hdr,
            json={
                "human_decision": decision,
                "decision_reason": f"Testing {decision}",
                "override_reason": "OTHER",
            },
        )
        assert res.status_code == 200
        assert res.json()["human_decision"] == decision


def test_unavailable_ai_provider_returns_safe_500_without_leaking_key(monkeypatch):
    init_db()
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("AI_API_KEY", raising=False)

    res = client.post(
        "/api/copilot/DEMO-RS-004/ask",
        headers=_headers(),
        json={"question": "Why was this flagged?"},
    )
    assert res.status_code in (400, 500, 503)
    body = res.json()
    assert "AI_API_KEY" not in str(body)
    assert "Traceback" not in str(body)


def test_rbac_enforcement_across_roles():
    init_db()
    prev = app.dependency_overrides.pop(get_current_user, None)
    try:
        viewer_hdr = _headers("viewer", UserRole.READ_ONLY)
        analyst_hdr = _headers("analyst", UserRole.RISK_ANALYST)
        manager_hdr = _headers("manager", UserRole.RISK_MANAGER)

        assert client.post("/api/cases/DEMO-RS-001/investigate", headers=viewer_hdr).status_code == 403
        assert client.get("/api/risk-intelligence/overview", headers=analyst_hdr).status_code == 403
        assert client.post("/api/demo/start", headers=manager_hdr).status_code == 403
    finally:
        if prev is not None:
            app.dependency_overrides[get_current_user] = prev


def test_sensitive_data_filter_redacts_query_tokens_and_json_secrets():
    flt = SensitiveDataFilter()
    rec1 = logging.LogRecord("test", logging.INFO, "", 0, "GET /api/events/stream?token=supersecretjwt123", (), None)
    flt.filter(rec1)
    assert "supersecretjwt123" not in rec1.msg
    assert "[REDACTED]" in rec1.msg

    rec2 = logging.LogRecord("test", logging.INFO, "", 0, '{"password": "my_secret_pw"}', (), None)
    flt.filter(rec2)
    assert "my_secret_pw" not in rec2.msg
    assert "[REDACTED]" in rec2.msg


def test_public_demo_mode_blocks_admin_and_seeds_empty_db(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.models import Base, Transaction, User
    from app.database.seed_demo import seed_synthetic_portfolio_data
    from app.auth.service import seed_demo_users, get_user_by_username
    from app.core import config

    s = Settings(
        RISOLVE_ENV="production",
        RISOLVE_AUTH_MODE="public_demo",
        RISOLVE_AUTH_SECRET="b" * 40,
        RISOLVE_ALLOWED_ORIGINS="https://risolve.vercel.app",
    )
    s.validate_configuration()

    db_file = tmp_path / "ephemeral_render.db"
    eng = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    TestSession = sessionmaker(bind=eng)
    db = TestSession()
    try:
        monkeypatch.setattr(config.settings, "RISOLVE_AUTH_MODE", "public_demo")
        seed_demo_users(db)
        assert db.query(User).filter(User.username == "admin").first() is None
        assert db.query(User).filter(User.username == "analyst").first() is not None
        assert get_user_by_username(db, "admin") is None

        seeded = seed_synthetic_portfolio_data(db, total_transactions=60)
        assert seeded is True
        assert db.query(Transaction).count() == 60
        assert db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first() is not None
    finally:
        db.close()
        eng.dispose()


def test_public_demo_blocks_admin_login_and_simulator_routes(monkeypatch):
    from app.core import config

    init_db()
    prev = app.dependency_overrides.pop(get_current_user, None)
    monkeypatch.setattr(config.settings, "RISOLVE_AUTH_MODE", "public_demo")
    try:
        # Admin login must be rejected in public_demo mode
        admin_login = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
        assert admin_login.status_code == 401

        # Non-admin demo roles can log in, but cannot access admin routes or simulator controls
        for uname, pw in (("analyst", "analyst123"), ("manager", "manager123"), ("viewer", "viewer123")):
            login_res = client.post("/api/auth/login", json={"username": uname, "password": pw})
            assert login_res.status_code == 200
            hdr = {"Authorization": f"Bearer {login_res.json()['access_token']}"}
            assert client.get("/api/auth/users", headers=hdr).status_code == 403
            assert client.post("/api/demo/start", headers=hdr).status_code == 403
            assert client.post("/api/demo/pause", headers=hdr).status_code == 403
            assert client.post("/api/demo/stop", headers=hdr).status_code == 403
    finally:
        if prev is not None:
            app.dependency_overrides[get_current_user] = prev
