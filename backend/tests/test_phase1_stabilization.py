import os
import sys
import asyncio
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.core.config import Settings
from app.database.session import init_db, SessionLocal
from app.auth.security import create_access_token
from app.models.user import UserRole
from app.models.transaction import Transaction
from app.models.risk_case import RiskCase
from app.services.copilot import build_copilot_context
from app.events.demo_simulator import demo_simulator
from app.ai.provider import get_ai_provider, MockProvider

client = TestClient(app)


def _auth_headers(username="analyst", role=UserRole.RISK_ANALYST):
    token = create_access_token({"sub": username, "role": role})
    return {"Authorization": f"Bearer {token}"}


def test_production_config_rejects_demo_auth_mode():
    with pytest.raises(ValueError, match="RISOLVE_AUTH_MODE='demo'"):
        Settings(
            RISOLVE_ENV="production",
            RISOLVE_AUTH_MODE="demo",
            RISOLVE_AUTH_SECRET="a" * 40,
        ).validate_configuration()


def test_production_config_accepts_production_auth_with_strong_secret():
    s = Settings(
        RISOLVE_ENV="production",
        RISOLVE_AUTH_MODE="production",
        RISOLVE_AUTH_SECRET="a" * 40,
    )
    s.validate_configuration()


def test_deployment_files_do_not_mix_production_and_demo_auth():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    with open(os.path.join(root, "Dockerfile"), "r", encoding="utf-8") as f:
        dockerfile = f.read()
    assert "RISOLVE_AUTH_MODE=production" in dockerfile
    assert "RISOLVE_AUTH_MODE=demo" not in dockerfile

    with open(os.path.join(root, "docker-compose.yml"), "r", encoding="utf-8") as f:
        compose = f.read()
    assert "RISOLVE_AUTH_MODE=demo" not in compose
    assert "RISOLVE_ALLOWED_ORIGINS=*" not in compose


def test_query_token_rejected_on_rest_endpoints():
    from app.auth.dependencies import get_current_user
    prev_override = app.dependency_overrides.pop(get_current_user, None)
    try:
        token = create_access_token({"sub": "analyst", "role": UserRole.RISK_ANALYST})
        res = client.get(f"/api/transactions/?token={token}")
        assert res.status_code == 401
    finally:
        if prev_override is not None:
            app.dependency_overrides[get_current_user] = prev_override


def test_overview_metrics_endpoint_returns_real_counts():
    init_db()
    res = client.get("/api/transactions/overview-metrics", headers=_auth_headers())
    assert res.status_code == 200
    data = res.json()
    assert "total_transactions" in data
    assert "elevated_risk_count" in data
    assert "conflicting_count" in data
    assert isinstance(data["total_transactions"], int)


def test_copilot_context_includes_resolution_plan():
    init_db()
    db = SessionLocal()
    try:
        tx = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
        if not tx:
            pytest.skip("DEMO-RS-004 not present in test database")
        ctx = build_copilot_context(db, "DEMO-RS-004")
        assert ctx["resolution"] != {}
        assert ctx["resolution"]["recommended_action"] is not None
        assert ctx["resolution"]["priority"] in ("LOW", "MEDIUM", "HIGH")
    finally:
        db.close()


def test_risk_ops_analytics_includes_override_reasons():
    init_db()
    res = client.get(
        "/api/risk-operations/analytics",
        headers=_auth_headers("manager", UserRole.RISK_MANAGER),
    )
    assert res.status_code == 200
    data = res.json()
    assert "override_reasons" in data
    assert isinstance(data["override_reasons"], dict)


def test_demo_simulator_persists_simulated_transaction():
    init_db()
    asyncio.run(demo_simulator._emit_simulated_transaction())
    res = client.get("/api/transactions/", headers=_auth_headers())
    assert res.status_code == 200
    txs = res.json()
    sim_txs = [t for t in txs if t.get("is_simulated") is True]
    assert len(sim_txs) >= 1


def test_ai_provider_mock_default_and_gemini_sdk_wiring(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    assert isinstance(get_ai_provider(), MockProvider)

    fake_client = MagicMock()
    fake_response = MagicMock()
    fake_response.parsed = {"ok": True}
    fake_client.models.generate_content.return_value = fake_response

    fake_genai = MagicMock()
    fake_genai.Client.return_value = fake_client
    fake_types = MagicMock()

    with patch.dict(sys.modules, {"google": MagicMock(genai=fake_genai), "google.genai": fake_genai, "google.genai.types": fake_types}):
        monkeypatch.setenv("AI_PROVIDER", "gemini")
        monkeypatch.setenv("LLM_API_KEY", "test-key-not-real")
        provider = get_ai_provider()
        out = provider.generate_structured_response("test prompt", dict)
        assert out == {"ok": True}
        fake_genai.Client.assert_called_once_with(api_key="test-key-not-real")
