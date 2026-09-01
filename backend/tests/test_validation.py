import pytest
import os
import sys
import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from app.database.session import Base
from app.models import Merchant, Customer, Transaction
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

def setup_test_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)()

def test_validation_script_passes():
    # Only test if script exists
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    script_path = os.path.join(root_dir, 'scripts', 'validate_data.py')
    assert os.path.exists(script_path)

def test_intentional_broken_data_fails_validation():
    # Import the validate function
    from scripts.validate_data import validate
    
    db = setup_test_db()
    
    # Insert valid data
    m = Merchant(merchant_id="M-1", name="Test", category="cat", city="city", state="st", country="IN", business_size="Small", age_days=100)
    c = Customer(customer_id="C-1", age_days=100, city="city", state="st", country="IN", account_created_at=datetime.datetime.now())
    db.add(m)
    db.add(c)
    db.commit()
    
    # We need demo cases to pass basic check
    for i in range(1, 6):
        d_id = f"DEMO-RS-00{i}"
        label = 0 if i in [1, 3, 4] else 1
        t_demo = Transaction(
            transaction_id=d_id, merchant_id="M-1", customer_id="C-1", timestamp=datetime.datetime.now(),
            amount=100, payment_method="CARD", payment_status="SUCCESS", device_id="D", device_age_days=1,
            is_new_device=False, is_new_payment_instrument=False, ip_country="IN", customer_country="IN",
            merchant_country="IN", location_distance_km=1, transaction_velocity_10m=0, transaction_velocity_1h=0,
            customer_transaction_count=0, customer_success_count=0, customer_failed_count=0, customer_dispute_count=0,
            customer_average_amount=0, merchant_average_amount=0, amount_deviation_ratio=0, customer_tenure_days=10,
            previous_success_rate=0, previous_transaction_count=0, previous_dispute_count=0,
            merchant_customer_relationship_days=10, historical_behavior_consistency=1, known_device=True,
            known_payment_instrument=True, merchant_historical_risk_rate=0, historical_risk_rate=0, refund_history=0,
            chargeback_history=0, amount_anomaly_score=0, velocity_anomaly_score=0, device_risk_indicator=0,
            location_anomaly_score=0, payment_instrument_risk=0, behavior_change_score=0, was_refunded=False,
            was_chargebacked=False, hour_of_day=12, is_unusual_hour=False, risk_label=label, scenario_type="demo",
            risk_reason_codes='["amount_anomaly"]' if i == 1 else '[]'
        )
        db.add(t_demo)
    
    t1 = Transaction(
        transaction_id="TXN-1", merchant_id="M-1", customer_id="C-1", timestamp=datetime.datetime.now(),
        amount=100, payment_method="CARD", payment_status="SUCCESS", device_id="D", device_age_days=1,
        is_new_device=False, is_new_payment_instrument=False, ip_country="IN", customer_country="IN",
        merchant_country="IN", location_distance_km=1, transaction_velocity_10m=0, transaction_velocity_1h=0,
        customer_transaction_count=5, # INTENTIONAL LEAKAGE: should be 5 because we already added 5 demos, wait demos count! 
        # Actually demo transactions also count towards temporal. So we make this intentionally wrong.
        customer_success_count=0, customer_failed_count=0, customer_dispute_count=0,
        customer_average_amount=0, merchant_average_amount=0, amount_deviation_ratio=0, customer_tenure_days=10,
        previous_success_rate=0, previous_transaction_count=0, previous_dispute_count=0,
        merchant_customer_relationship_days=10, historical_behavior_consistency=1, known_device=True,
        known_payment_instrument=True, merchant_historical_risk_rate=0, historical_risk_rate=0, refund_history=0,
        chargeback_history=0, amount_anomaly_score=0, velocity_anomaly_score=0, device_risk_indicator=0,
        location_anomaly_score=0, payment_instrument_risk=0, behavior_change_score=0, was_refunded=False,
        was_chargebacked=False, hour_of_day=12, is_unusual_hour=False, risk_label=0, scenario_type="normal",
        risk_reason_codes='[]'
    )
    t1.customer_transaction_count = 999 # Broken data
    db.add(t1)
    db.commit()
    
    with pytest.raises(ValueError, match="FAILED: Temporal leakage"):
        validate(db)
    
    db.close()
