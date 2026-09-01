import pytest
from fastapi.testclient import TestClient
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app.main import app
from app.database.session import SessionLocal
from app.models.transaction import Transaction

# Depending on fastapi version, TestClient might not take app directly but requires transport.
# In this environment, httpx is 0.27.0 so TestClient(app) works.
client = TestClient(app)

def get_demo_transactions():
    db = SessionLocal()
    demos = db.query(Transaction).filter(Transaction.transaction_id.like("DEMO-%")).order_by(Transaction.transaction_id).all()
    db.close()
    return demos

def test_investigation_endpoint_exists():
    response = client.get("/api/investigations/NONEXISTENT")
    assert response.status_code == 404

def test_demo_cases():
    demos = get_demo_transactions()
    assert len(demos) == 5, "Expected 5 demo transactions"
    
    for demo in demos:
        t_id = demo.transaction_id
        response = client.get(f"/api/investigations/{t_id}")
        assert response.status_code == 200
        
        data = response.json()
        
        assert data['transaction_id'] == t_id
        assert 'risk_assessment' in data
        assert 'risk_evidence' in data
        assert 'trust_evidence' in data
        assert 'conflicting_evidence' in data
        assert 'missing_evidence' in data
        
        # Test specific expectations
        if t_id == "DEMO-RS-001":
            # Legitimate High Value -> Should have amount anomaly risk evidence
            has_amount_anomaly = any(e['type'] == 'amount_anomaly' for e in data['risk_evidence'])
            assert has_amount_anomaly, "DEMO-RS-001 should have an amount anomaly"
            
        elif t_id == "DEMO-RS-004":
            # Conflicting Evidence -> Should trigger the conflicting flag
            assert data['conflicting_evidence'] is True, "DEMO-RS-004 should have conflicting evidence"

        elif t_id == "DEMO-RS-003":
            # Normal
            assert data['conflicting_evidence'] is False

def test_missing_evidence():
    demos = get_demo_transactions()
    t_id = demos[0].transaction_id
    response = client.get(f"/api/investigations/{t_id}")
    data = response.json()
    assert len(data['missing_evidence']) > 0
    assert "customer_confirmation_unavailable" in data['missing_evidence']
