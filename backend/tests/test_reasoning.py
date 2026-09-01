import pytest
from fastapi.testclient import TestClient
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app.main import app
from app.database.session import SessionLocal
from app.models.transaction import Transaction

client = TestClient(app)

# Ensure provider is mock
os.environ["AI_PROVIDER"] = "mock"

def get_demo_transactions():
    db = SessionLocal()
    demos = db.query(Transaction).filter(Transaction.transaction_id.like("DEMO-%")).order_by(Transaction.transaction_id).all()
    db.close()
    return demos

def test_reasoning_endpoint_exists():
    response = client.get("/api/reasoning/NONEXISTENT")
    assert response.status_code == 404

def test_demo_cases_reasoning():
    demos = get_demo_transactions()
    assert len(demos) == 5, "Expected 5 demo transactions"
    
    for demo in demos:
        t_id = demo.transaction_id
        response = client.get(f"/api/reasoning/{t_id}")
        assert response.status_code == 200
        
        data = response.json()
        
        assert data['transaction_id'] == t_id
        assert 'overall_assessment' in data
        assert 'ml_risk_probability' in data
        assert 'reasoning' in data
        assert 'recommended_next_step' in data
        
        # Test DEMO-RS-004 logic (Conflict)
        if t_id == "DEMO-RS-004":
            assert data['overall_assessment'] == "REVIEW_RECOMMENDED"
            assert data['recommended_next_step'] == "MANUAL_REVIEW"
            assert len(data['conflicting_evidence']) > 0
            
        # Test ML Preservation
        assert isinstance(data['ml_risk_probability'], float)
        assert data['ml_risk_probability'] >= 0.0

def test_missing_evidence_preservation():
    t_id = "DEMO-RS-001"
    response = client.get(f"/api/reasoning/{t_id}")
    data = response.json()
    assert len(data['missing_information']) > 0
    assert "customer_confirmation_unavailable" in data['missing_information']
