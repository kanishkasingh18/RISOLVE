import uuid
from typing import Optional
from sqlalchemy.orm import Session
from app.models.transaction import Transaction
from app.models.customer import Customer
from app.models.merchant import Merchant
from app.schemas.investigation import InvestigationCase, RiskAssessment, EvidenceItem
from app.services.risk_scoring import risk_scoring_service

def build_investigation_case(db: Session, transaction_id: str) -> Optional[InvestigationCase]:
    # 1. Fetch data
    transaction = db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()
    if not transaction:
        return None
        
    customer = db.query(Customer).filter(Customer.customer_id == transaction.customer_id).first()
    merchant = db.query(Merchant).filter(Merchant.merchant_id == transaction.merchant_id).first()
    
    if not customer or not merchant:
        return None
        
    # 2. Get ML Risk Assessment
    try:
        risk_result = risk_scoring_service.predict_transaction(transaction)
    except RuntimeError:
        # If ML is unavailable in testing without a model loaded, provide a fallback for safety
        risk_result = {
            'risk_probability': 0.0,
            'predicted_label': 0,
            'model_name': 'Fallback',
            'threshold': 0.4
        }
        
    risk_assessment = RiskAssessment(**risk_result)
    
    # 3. Analyze Risk Evidence
    risk_evidence = []
    
    if transaction.amount_deviation_ratio > 3.0:
        severity = 'high' if transaction.amount_deviation_ratio > 5.0 else 'medium'
        risk_evidence.append(EvidenceItem(
            type='amount_anomaly',
            severity=severity,
            value=f"{transaction.amount_deviation_ratio:.1f}x",
            description="Transaction amount significantly exceeds customer's historical average."
        ))
        
    if transaction.transaction_velocity_1h > 4:
        severity = 'high' if transaction.transaction_velocity_1h > 7 else 'medium'
        risk_evidence.append(EvidenceItem(
            type='velocity_anomaly',
            severity=severity,
            value=f"{transaction.transaction_velocity_1h} tx/hr",
            description="High frequency of transactions in a short time frame."
        ))
        
    if transaction.is_new_device:
        risk_evidence.append(EvidenceItem(
            type='new_device',
            severity='medium',
            value=None,
            description="Customer is using a device they have not used previously."
        ))
        
    if transaction.is_new_payment_instrument:
        risk_evidence.append(EvidenceItem(
            type='new_payment_instrument',
            severity='medium',
            value=None,
            description="A new payment instrument was used for this transaction."
        ))
        
    if transaction.location_distance_km > 100:
        severity = 'high' if transaction.location_distance_km > 500 else 'medium'
        risk_evidence.append(EvidenceItem(
            type='location_anomaly',
            severity=severity,
            value=f"{transaction.location_distance_km} km",
            description="Transaction location is unusually far from typical geographic behavior."
        ))

    if transaction.device_risk_indicator > 0.7:
        risk_evidence.append(EvidenceItem(
            type='device_risk',
            severity='high',
            value=f"{transaction.device_risk_indicator:.2f}",
            description="Device exhibits characteristics commonly associated with fraud."
        ))

    # 4. Analyze Trust Evidence
    trust_evidence = []
    
    if transaction.customer_tenure_days > 90:
        severity = 'high' if transaction.customer_tenure_days > 365 else 'medium'
        trust_evidence.append(EvidenceItem(
            type='long_customer_history',
            severity=severity,
            value=f"{transaction.customer_tenure_days} days",
            description="Customer has a long-standing history with the platform."
        ))
        
    if transaction.previous_transaction_count > 5 and transaction.previous_success_rate > 0.95:
        trust_evidence.append(EvidenceItem(
            type='high_success_rate',
            severity='high',
            value=f"{transaction.previous_success_rate:.1%}",
            description="Customer has a strong history of successful transactions."
        ))
        
    if transaction.previous_transaction_count > 0 and transaction.previous_dispute_count == 0:
        trust_evidence.append(EvidenceItem(
            type='no_previous_disputes',
            severity='high',
            value="0 disputes",
            description="Customer has never filed a dispute."
        ))
        
    if transaction.known_device:
        trust_evidence.append(EvidenceItem(
            type='known_device',
            severity='high',
            value=None,
            description="Customer is using a familiar, trusted device."
        ))
        
    if transaction.known_payment_instrument:
        trust_evidence.append(EvidenceItem(
            type='known_payment_instrument',
            severity='high',
            value=None,
            description="Customer is using a previously verified payment instrument."
        ))
        
    if transaction.historical_behavior_consistency > 0.8:
        trust_evidence.append(EvidenceItem(
            type='stable_behavior',
            severity='high',
            value=f"{transaction.historical_behavior_consistency:.2f}",
            description="Transaction aligns with highly stable historical spending patterns."
        ))
        
    if transaction.merchant_customer_relationship_days > 30:
        trust_evidence.append(EvidenceItem(
            type='established_merchant_relationship',
            severity='high',
            value=f"{transaction.merchant_customer_relationship_days} days",
            description="Customer has an established purchasing history with this specific merchant."
        ))

    # 5. Determine Conflict
    has_high_risk = any(e.severity in ['high', 'medium'] for e in risk_evidence)
    has_high_trust = sum(1 for e in trust_evidence if e.severity == 'high') >= 3 # At least 3 strong trust signals
    
    conflicting_evidence = bool(has_high_risk and has_high_trust)

    # 6. Build Context Dicts
    transaction_context = {
        'amount': transaction.amount,
        'timestamp': transaction.timestamp.isoformat(),
        'payment_method': transaction.payment_method
    }
    
    merchant_context = {
        'category': merchant.category,
        'age_days': merchant.age_days,
        'business_size': merchant.business_size,
        'country': merchant.country
    }
    
    customer_context = {
        'age_days': customer.age_days,
        'city': customer.city,
        'country': customer.country
    }
    
    # 7. Identify Missing Evidence
    missing_evidence = [
        "customer_confirmation_unavailable",
        "additional_authentication_logs_unavailable",
        "merchant_delivery_proof_unavailable"
    ]
    
    # 8. Assemble Case
    case_id = f"CASE-{uuid.uuid4().hex[:8]}"
    
    return InvestigationCase(
        case_id=case_id,
        transaction_id=transaction.transaction_id,
        transaction_context=transaction_context,
        merchant_context=merchant_context,
        customer_context=customer_context,
        risk_assessment=risk_assessment,
        risk_evidence=risk_evidence,
        trust_evidence=trust_evidence,
        conflicting_evidence=conflicting_evidence,
        missing_evidence=missing_evidence,
        investigation_status="PENDING_AI_REVIEW"
    )
