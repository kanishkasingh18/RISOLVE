import pytest
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from app.services.risk_scoring import risk_scoring_service, RiskScoringService
from app.models.transaction import Transaction
from app.database.session import SessionLocal

def test_service_initialization():
    assert risk_scoring_service.model is not None, "Model should be loaded if it exists"
    assert risk_scoring_service.metadata is not None, "Metadata should be loaded"

def test_feature_exclusion():
    features = risk_scoring_service.metadata['features']
    excluded = risk_scoring_service.metadata['excluded_features']
    
    assert "risk_label" not in features
    assert "transaction_id" not in features
    assert "timestamp" not in features
    
    assert "risk_label" in excluded
    assert "transaction_id" in excluded

def test_demo_cases_prediction():
    db = SessionLocal()
    demos = db.query(Transaction).filter(Transaction.transaction_id.like("DEMO-%")).all()
    assert len(demos) > 0, "Demo transactions not found in DB"
    
    for tx in demos:
        result = risk_scoring_service.predict_transaction(tx)
        
        assert "risk_probability" in result
        assert "predicted_label" in result
        assert "model_name" in result
        assert "threshold" in result
        
        assert 0.0 <= result['risk_probability'] <= 1.0
        assert result['predicted_label'] in [0, 1]
        
    db.close()


def test_hero_case_canonical_model_truth():
    """Verify DEMO-RS-004 prediction strictly matches direct inference from risk_model.joblib."""
    db = SessionLocal()
    tx = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
    assert tx is not None
    
    result = risk_scoring_service.predict_transaction(tx)
    db.close()

    # Exact prediction from serialized risk_model.joblib artifact
    assert round(result['risk_probability'], 2) == 0.78
    assert result['predicted_label'] == 1

