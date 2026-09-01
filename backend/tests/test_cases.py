import pytest
from fastapi.testclient import TestClient
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app.main import app
from app.database.session import SessionLocal
from app.models.risk_case import RiskCase

client = TestClient(app)
os.environ["AI_PROVIDER"] = "mock"

def test_case_lifecycle():
    t_id = "DEMO-RS-004"
    
    # Reset case to NEW for a clean lifecycle test
    db = SessionLocal()
    existing = db.query(RiskCase).filter(RiskCase.transaction_id == t_id).first()
    if existing:
        db.delete(existing)
        db.commit()
    db.close()
    
    # 1. Fetch case (should create NEW)
    res1 = client.get(f"/api/cases/{t_id}")
    assert res1.status_code == 200
    assert res1.json()["status"] == "NEW"
    
    # Idempotency check: fetching again shouldn't duplicate
    db = SessionLocal()
    count = db.query(RiskCase).filter(RiskCase.transaction_id == t_id).count()
    db.close()
    assert count == 1
    
    # 2. Investigate (should transition to REVIEW_READY)
    res2 = client.post(f"/api/cases/{t_id}/investigate")
    assert res2.status_code == 200
    assert res2.json()["status"] == "REVIEW_READY"
    
    # 3. Review (should transition to REVIEWED)
    res3 = client.post(f"/api/cases/{t_id}/review", json={"note": "Test human review note"})
    assert res3.status_code == 200
    data = res3.json()
    assert data["status"] == "REVIEWED"
    assert data["review_note"] == "Test human review note"
    assert data["reviewed_at"] is not None
