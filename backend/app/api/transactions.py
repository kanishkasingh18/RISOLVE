from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.models.transaction import Transaction
from app.models.risk_case import RiskCase
from app.services.risk_scoring import risk_scoring_service
from app.services.investigation import build_investigation_case
from app.services.case_intelligence import build_case_intelligence
from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/")
def get_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = 50
):
    demo_txs = db.query(Transaction).filter(Transaction.transaction_id.like("DEMO-%")).all()
    other_txs = db.query(Transaction).filter(~Transaction.transaction_id.like("DEMO-%")).order_by(Transaction.timestamp.desc()).limit(limit).all()
    all_txs = demo_txs + other_txs
    
    # Batch fetch cases for these transactions
    tx_ids = [tx.transaction_id for tx in all_txs]
    cases = db.query(RiskCase).filter(RiskCase.transaction_id.in_(tx_ids)).all()
    case_map = {c.transaction_id: c for c in cases}
    
    result = []
    for tx in all_txs:
        c = case_map.get(tx.transaction_id)
        case_status = c.status if c else "NEW"
        ai_recommendation = c.ai_recommendation if c else None
        human_decision = c.human_decision if c else None
        
        # Calculate risk score & conflict status
        try:
            risk_res = risk_scoring_service.predict_transaction(tx)
            ml_prob = risk_res["risk_probability"]
        except Exception:
            ml_prob = 0.0
            
        try:
            intel = build_case_intelligence(db, tx.transaction_id)
            priority_score = intel.case_priority_score if intel else round(ml_prob * 100, 1)
            priority_lvl = intel.priority_level if intel else ("HIGH" if ml_prob >= 0.7 else "MEDIUM" if ml_prob >= 0.4 else "LOW")
            conflicting = intel.conflicting_evidence if intel else False
        except Exception:
            priority_score = round(ml_prob * 100, 1)
            priority_lvl = "HIGH" if ml_prob >= 0.7 else "MEDIUM" if ml_prob >= 0.4 else "LOW"
            conflicting = False

        result.append({
            "transaction_id": tx.transaction_id,
            "merchant_id": tx.merchant_id,
            "customer_id": tx.customer_id,
            "amount": tx.amount,
            "timestamp": tx.timestamp.isoformat(),
            "payment_method": tx.payment_method,
            "case_status": case_status,
            "ml_risk_probability": ml_prob,
            "priority_score": priority_score,
            "priority_level": priority_lvl,
            "conflicting_evidence": conflicting,
            "ai_recommendation": ai_recommendation,
            "human_decision": human_decision,
        })
    return result
