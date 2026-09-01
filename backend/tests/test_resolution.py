import pytest
from fastapi.testclient import TestClient
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app.main import app
from app.database.session import SessionLocal
from app.models.transaction import Transaction
from app.services.resolution import build_resolution_plan

client = TestClient(app)
os.environ["AI_PROVIDER"] = "mock"

def get_demo_transactions():
    db = SessionLocal()
    demos = db.query(Transaction).filter(Transaction.transaction_id.like("DEMO-%")).order_by(Transaction.transaction_id).all()
    db.close()
    return demos

def test_resolution_endpoint_exists():
    response = client.get("/api/resolution/NONEXISTENT")
    assert response.status_code == 404

def test_demo_cases_resolution():
    demos = get_demo_transactions()
    assert len(demos) == 5, "Expected 5 demo transactions"
    
    for demo in demos:
        t_id = demo.transaction_id
        response = client.get(f"/api/resolution/{t_id}")
        assert response.status_code == 200
        data = response.json()
        
        assert 'recommended_action' in data
        assert 'priority' in data
        assert 'evidence_completeness' in data
        assert 'draft_response' in data
        
        # Test DEMO-RS-004 logic (Conflict)
        if t_id == "DEMO-RS-004":
            assert data['recommended_action'] == "MANUAL_REVIEW"
            assert data['priority'] == "MEDIUM"

def test_hallucination_prevention():
    # Pass the flag to trigger the hallucination mock in the provider
    db = SessionLocal()
    plan = build_resolution_plan(db, "DEMO-RS-001", is_hallucination_test=True)
    db.close()
    
    assert plan.missing_evidence is not None
    assert "customer_confirmation_unavailable" in plan.missing_evidence
    assert "unavailable" in plan.draft_response.lower() or "not available" in plan.draft_response.lower()
