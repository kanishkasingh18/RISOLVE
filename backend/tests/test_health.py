from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check():
    """GET /api/health must return HTTP 200 and healthy status."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "risolve-api"
    assert "timestamp" in data


def test_readiness_check_healthy():
    """GET /api/readiness must return HTTP 200 and ready status when components are available."""
    response = client.get("/api/readiness")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert "components" in data
    assert data["components"]["database"]["status"] == "connected"
    assert data["components"]["tables"]["status"] == "all_present"
    assert data["components"]["ml_model"]["status"] == "loaded"
    assert data["components"]["ai_provider"]["status"] == "available"
