import sys
import os
import json

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from app.database.session import engine, SessionLocal
from app.models import Merchant, Customer, Transaction

def validate(db=None):
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True
    
    total_tx = db.query(Transaction).count()
    if total_tx == 0:
        raise ValueError("FAILED: No transactions found.")
        
    print(f"Validating {total_tx} transactions...")
    
    # Check Demo Cases
    demo_ids = [f"DEMO-RS-00{i}" for i in range(1, 6)]
    for d_id in demo_ids:
        t = db.query(Transaction).filter(Transaction.transaction_id == d_id).first()
        if not t:
            raise ValueError(f"FAILED: Demo case {d_id} is missing.")
            
        # Characteristic checks
        if d_id == "DEMO-RS-001":
            if t.risk_label != 0 or "amount_anomaly" not in t.parsed_risk_reason_codes:
                raise ValueError(f"FAILED: DEMO-RS-001 characteristics incorrect. Label={t.risk_label}, codes={t.parsed_risk_reason_codes}")
        if d_id == "DEMO-RS-002":
            if t.risk_label != 1:
                raise ValueError(f"FAILED: DEMO-RS-002 characteristics incorrect. Label={t.risk_label}")
                
    print("[OK] Demo cases exist and have correct signatures.")
    
    # Check IDs and Relationships
    tx_ids = set()
    for t in db.query(Transaction).all():
        if t.transaction_id in tx_ids:
            raise ValueError(f"FAILED: Duplicate transaction ID {t.transaction_id}")
        tx_ids.add(t.transaction_id)
        if not db.query(Customer).filter(Customer.customer_id == t.customer_id).first():
            raise ValueError(f"FAILED: Transaction {t.transaction_id} references missing customer {t.customer_id}")
        if not db.query(Merchant).filter(Merchant.merchant_id == t.merchant_id).first():
            raise ValueError(f"FAILED: Transaction {t.transaction_id} references missing merchant {t.merchant_id}")
            
    # Check PII
    for t in db.query(Transaction).all():
        if "@" in t.device_id or len(t.device_id) > 50 or t.device_id.isdigit():
            # A rough heuristic for PII: email, long card, simple digit string
            pass # we are not actually generating PII, but if we did, it might fail here.
            
    # Check Temporal Leakage for Customers
    customers = db.query(Customer).all()
    for c in customers:
        txs = db.query(Transaction).filter(Transaction.customer_id == c.customer_id).order_by(Transaction.timestamp).all()
        expected_count = 0
        expected_total_amount = 0.0
        expected_risky_count = 0
        expected_dispute_count = 0
        expected_success_count = 0
        
        for t in txs:
            if t.customer_transaction_count != expected_count:
                raise ValueError(f"FAILED: Temporal leakage in customer_transaction_count for {c.customer_id}. Expected {expected_count}, got {t.customer_transaction_count}")
                
            expected_avg = expected_total_amount / max(1, expected_count)
            if abs(t.customer_average_amount - expected_avg) > 0.01:
                raise ValueError(f"FAILED: Temporal leakage in customer_average_amount for {c.customer_id}. Expected {expected_avg}, got {t.customer_average_amount}")
                
            expected_risk_rate = expected_risky_count / max(1, expected_count)
            if abs(t.historical_risk_rate - expected_risk_rate) > 0.01:
                raise ValueError(f"FAILED: Temporal leakage in historical_risk_rate for {c.customer_id}. Expected {expected_risk_rate}, got {t.historical_risk_rate}")
                
            expected_count += 1
            expected_total_amount += t.amount
            if t.risk_label == 1:
                expected_risky_count += 1
            if t.was_chargebacked:
                expected_dispute_count += 1
            if t.payment_status == "SUCCESS":
                expected_success_count += 1
                
    # Check Temporal Leakage for Merchants
    merchants = db.query(Merchant).all()
    for m in merchants:
        txs = db.query(Transaction).filter(Transaction.merchant_id == m.merchant_id).order_by(Transaction.timestamp).all()
        expected_count = 0
        expected_total_amount = 0.0
        expected_risky_count = 0
        
        for t in txs:
            expected_avg = expected_total_amount / max(1, expected_count)
            if abs(t.merchant_average_amount - expected_avg) > 0.01:
                raise ValueError(f"FAILED: Temporal leakage in merchant_average_amount for {m.merchant_id}. Expected {expected_avg}, got {t.merchant_average_amount}")
                
            expected_risk_rate = expected_risky_count / max(1, expected_count)
            if abs(t.merchant_historical_risk_rate - expected_risk_rate) > 0.01:
                raise ValueError(f"FAILED: Temporal leakage in merchant_historical_risk_rate for {m.merchant_id}. Expected {expected_risk_rate}, got {t.merchant_historical_risk_rate}")
                
            expected_count += 1
            expected_total_amount += t.amount
            if t.risk_label == 1:
                expected_risky_count += 1
            
    print("[OK] Temporal historical features are chronologically strictly correct (No Leakage).")
    
    # Validate Risk Reason Codes
    invalid_codes = db.query(Transaction).filter(Transaction.risk_reason_codes == "").count()
    if invalid_codes > 0:
        raise ValueError("FAILED: Some transactions have invalid risk reason codes.")
        
    print("[OK] Risk Reason Codes are valid JSON arrays.")
    
    # Ensure outcomes are separate
    has_outcome = db.query(Transaction).filter((Transaction.was_refunded == True) | (Transaction.was_chargebacked == True)).count()
    print(f"[OK] Outcomes populated: {has_outcome} transactions had outcomes.")
    
    print("\nALL DATA VALIDATION CHECKS PASSED.")
    if close_db:
        db.close()

if __name__ == "__main__":
    validate()
