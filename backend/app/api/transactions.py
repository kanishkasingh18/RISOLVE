from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.database.session import get_db
from app.models.transaction import Transaction
from app.models.risk_case import RiskCase
from app.services.risk_scoring import risk_scoring_service
from app.services.case_intelligence import build_case_intelligence
from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter()

@router.get("/overview-metrics")
def get_overview_metrics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total_transactions = db.query(Transaction).count()
    elevated_risk_count = db.query(Transaction).filter(
        or_(
            Transaction.risk_label == 1,
            Transaction.amount_anomaly_score > 0.5,
            Transaction.velocity_anomaly_score > 0.5,
            Transaction.device_risk_indicator > 0.5,
        )
    ).count()
    simulated_count = db.query(Transaction).filter(
        or_(
            Transaction.transaction_id.like("SIM-TX-%"),
            Transaction.scenario_type == "SIMULATION",
        )
    ).count()
    target_txs = db.query(Transaction).filter(
        or_(
            Transaction.transaction_id.like("DEMO-%"),
            Transaction.transaction_id.like("SIM-TX-%"),
        )
    ).all()
    conflicting_count = 0
    for tx in target_txs:
        try:
            intel = build_case_intelligence(db, tx.transaction_id)
            if intel and intel.conflicting_evidence:
                conflicting_count += 1
        except Exception:
            pass
    return {
        "total_transactions": total_transactions,
        "elevated_risk_count": elevated_risk_count,
        "conflicting_count": conflicting_count,
        "simulated_count": simulated_count,
    }

@router.get("")
@router.get("/", include_in_schema=False)
def get_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = 50
):
    demo_txs = db.query(Transaction).filter(Transaction.transaction_id.like("DEMO-%")).all()
    sim_txs = db.query(Transaction).filter(Transaction.transaction_id.like("SIM-TX-%")).order_by(Transaction.timestamp.desc()).limit(25).all()
    other_txs = db.query(Transaction).filter(
        ~Transaction.transaction_id.like("DEMO-%"),
        ~Transaction.transaction_id.like("SIM-TX-%")
    ).order_by(Transaction.timestamp.desc()).limit(limit).all()
    all_txs = sim_txs + demo_txs + other_txs
    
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
            "is_simulated": tx.transaction_id.startswith("SIM-TX-") or tx.scenario_type == "SIMULATION",
        })
    return result
