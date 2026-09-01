import argparse
import random
import uuid
import datetime
import json
import os
import sys

# Add the project root to the python path to import app modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from app.database.session import engine, SessionLocal
from app.models import Base, Merchant, Customer, Transaction

MERCHANT_CATEGORIES = ['electronics', 'fashion', 'grocery', 'restaurants', 'education', 'travel', 'healthcare', 'services', 'home_and_lifestyle', 'digital_goods']
PAYMENT_METHODS = ['UPI', 'CARD', 'NETBANKING', 'WALLET']
COUNTRIES = ['IN']
CITIES = ['Mumbai', 'Delhi', 'Bangalore', 'Hyderabad', 'Chennai', 'Kolkata', 'Pune', 'Ahmedabad']

def parse_args():
    parser = argparse.ArgumentParser(description="RISOLVE Synthetic Data Generator")
    parser.add_argument("--transactions", type=int, default=20000, help="Total number of transactions (including demos)")
    parser.add_argument("--customers", type=int, default=800, help="Total number of customers")
    parser.add_argument("--merchants", type=int, default=75, help="Total number of merchants")
    parser.add_argument("--risk-rate", type=float, default=0.12, help="Approximate percentage of risky transactions")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    return parser.parse_args()

class GeneratorState:
    def __init__(self):
        self.merchants = {} # merchant_id -> dict of state
        self.customers = {} # customer_id -> dict of state

def generate_merchants(num_merchants):
    merchants_data = []
    merchants_state = {}
    for i in range(num_merchants):
        m_id = f"M-{uuid.uuid4().hex[:8].upper()}"
        merchants_data.append(Merchant(
            merchant_id=m_id,
            name=f"Merchant {i}",
            category=random.choice(MERCHANT_CATEGORIES),
            city=random.choice(CITIES),
            state="State",
            country="IN",
            business_size=random.choice(["Small", "Medium", "Large", "Enterprise"]),
            age_days=random.randint(30, 3650),
            total_transactions=0,
            average_transaction_amount=0.0
        ))
        merchants_state[m_id] = {
            "total_transactions": 0,
            "total_amount": 0.0,
            "risky_transactions": 0,
            "typical_amount": random.uniform(500, 10000)
        }
    return merchants_data, merchants_state

def generate_customers(num_customers):
    customers_data = []
    customers_state = {}
    for i in range(num_customers):
        c_id = f"C-{uuid.uuid4().hex[:8].upper()}"
        age_days = random.randint(10, 3650)
        customers_data.append(Customer(
            customer_id=c_id,
            age_days=age_days,
            city=random.choice(CITIES),
            state="State",
            country="IN",
            account_created_at=datetime.datetime.now() - datetime.timedelta(days=age_days),
            total_transactions=0,
            successful_transactions=0,
            failed_transactions=0,
            refund_count=0,
            dispute_count=0,
            average_transaction_amount=0.0,
            device_count=1,
            known_device_count=1
        ))
        customers_state[c_id] = {
            "total_transactions": 0,
            "successful_transactions": 0,
            "failed_transactions": 0,
            "refund_count": 0,
            "chargeback_count": 0,
            "total_amount": 0.0,
            "risky_transactions": 0,
            "known_devices": [f"DEV-{uuid.uuid4().hex[:8]}"],
            "known_payment_instruments": [f"PI-{uuid.uuid4().hex[:8]}"],
            "last_transaction_time": None,
            "last_city": random.choice(CITIES)
        }
    return customers_data, customers_state

def generate_transaction(t_id, timestamp, m_id, c_id, m_state, c_state, scenario, args):
    # Calculate historical features STRCITLY BEFORE generating the transaction details
    m_hist_risk_rate = m_state["risky_transactions"] / max(1, m_state["total_transactions"])
    c_hist_risk_rate = c_state["risky_transactions"] / max(1, c_state["total_transactions"])
    c_avg_amount = c_state["total_amount"] / max(1, c_state["total_transactions"])
    m_avg_amount = m_state["total_amount"] / max(1, m_state["total_transactions"])
    prev_success_rate = c_state["successful_transactions"] / max(1, c_state["total_transactions"])
    
    # Velocity proxy
    velocity_10m = 0
    velocity_1h = 0
    if c_state["last_transaction_time"]:
        diff_minutes = (timestamp - c_state["last_transaction_time"]).total_seconds() / 60.0
        if diff_minutes < 10: velocity_10m = 1
        if diff_minutes < 60: velocity_1h = 1
        
    # Transaction logic based on scenario
    amount = m_state["typical_amount"] * random.uniform(0.8, 1.2)
    device = c_state["known_devices"][0]
    is_new_device = False
    payment_inst = c_state["known_payment_instruments"][0]
    is_new_pi = False
    status = "SUCCESS"
    risk_label = 0
    reason_codes = []
    
    # Adjust for specific scenarios
    if scenario == "amount_anomaly":
        amount *= random.uniform(5.0, 10.0)
        risk_label = 1
        reason_codes.append("amount_anomaly")
    elif scenario == "velocity_anomaly":
        velocity_1h = random.randint(5, 15)
        velocity_10m = random.randint(3, 8)
        risk_label = 1
        reason_codes.append("velocity_anomaly")
    elif scenario == "new_device":
        device = f"DEV-{uuid.uuid4().hex[:8]}"
        is_new_device = True
        risk_label = 1
        reason_codes.append("new_device")
    elif scenario == "legitimate_high_value":
        amount *= random.uniform(4.0, 8.0)
        risk_label = 0
        reason_codes.append("amount_anomaly") # Risk signal is there, but label is 0
    elif scenario == "subtle_risk":
        amount *= random.uniform(1.5, 2.5)
        is_new_pi = True
        risk_label = 1
        reason_codes.append("subtle_amount_anomaly")
        reason_codes.append("new_payment_instrument")
    elif scenario == "failed_attempt_burst":
        velocity_10m = random.randint(3, 6)
        # We don't create phantom rows anymore. We just record high velocity and mark as failed attempt.
        status = "FAILED"
        risk_label = 1
        reason_codes.append("failed_attempt_burst")
    elif scenario == "geographic_anomaly":
        risk_label = 1
        reason_codes.append("geographic_anomaly")
    elif scenario == "payment_instrument_change":
        is_new_pi = True
        risk_label = 1
        reason_codes.append("payment_instrument_change")
    elif scenario == "behavior_change":
        amount *= random.uniform(2.0, 4.0)
        is_new_pi = True
        is_new_device = True
        risk_label = 1
        reason_codes.append("behavior_change")
    elif scenario == "coordinated_pattern":
        velocity_1h = random.randint(15, 30)
        risk_label = 1
        reason_codes.append("coordinated_pattern")
    elif scenario == "legitimate_travel":
        risk_label = 0
        reason_codes.append("geographic_anomaly")
    elif scenario == "legitimate_new_device":
        device = f"DEV-{uuid.uuid4().hex[:8]}"
        is_new_device = True
        risk_label = 0
        reason_codes.append("new_device")
    elif scenario == "legitimate_unusual_time":
        risk_label = 0
        reason_codes.append("unusual_time")
    
    # Outcomes
    was_refund = False
    was_cb = False
    if status == "SUCCESS":
        if risk_label == 1 and random.random() < 0.7:
            was_cb = True
        elif risk_label == 0 and random.random() < 0.05:
            was_refund = True
            
    if risk_label == 1 and len(reason_codes) == 0:
        reason_codes.append("general_anomaly")
        
    t = Transaction(
        transaction_id=t_id,
        merchant_id=m_id,
        customer_id=c_id,
        timestamp=timestamp,
        amount=amount,
        currency="INR",
        payment_method=random.choice(PAYMENT_METHODS),
        payment_status=status,
        device_id=device,
        device_age_days=30 if not is_new_device else 0,
        is_new_device=is_new_device,
        is_new_payment_instrument=is_new_pi,
        ip_country="IN",
        customer_country="IN",
        merchant_country="IN",
        location_distance_km=random.uniform(0, 50),
        
        transaction_velocity_10m=velocity_10m,
        transaction_velocity_1h=velocity_1h,
        customer_transaction_count=c_state["total_transactions"],
        customer_success_count=c_state["successful_transactions"],
        customer_failed_count=c_state["failed_transactions"],
        customer_dispute_count=c_state["chargeback_count"],
        customer_average_amount=c_avg_amount,
        merchant_average_amount=m_avg_amount,
        amount_deviation_ratio=amount / max(1, c_avg_amount),
        
        customer_tenure_days=(timestamp - (datetime.datetime.now() - datetime.timedelta(days=365))).days, # simplify
        previous_success_rate=prev_success_rate,
        previous_transaction_count=c_state["total_transactions"],
        previous_dispute_count=c_state["chargeback_count"],
        
        merchant_customer_relationship_days=random.randint(0, 365),
        historical_behavior_consistency=random.uniform(0.5, 1.0) if risk_label == 0 else random.uniform(0.1, 0.6),
        
        known_device=not is_new_device,
        known_payment_instrument=not is_new_pi,
        
        merchant_historical_risk_rate=m_hist_risk_rate,
        historical_risk_rate=c_hist_risk_rate,
        
        refund_history=c_state["refund_count"],
        chargeback_history=c_state["chargeback_count"],
        
        amount_anomaly_score=amount / max(1, m_avg_amount),
        velocity_anomaly_score=velocity_1h / 1.0,
        device_risk_indicator=1.0 if is_new_device else 0.0,
        location_anomaly_score=0.1,
        payment_instrument_risk=1.0 if is_new_pi else 0.0,
        behavior_change_score=random.uniform(0, 1),
        
        was_refunded=was_refund,
        was_chargebacked=was_cb,
        
        hour_of_day=random.choice([1, 2, 3, 4]) if scenario == "legitimate_unusual_time" else timestamp.hour,
        is_unusual_hour=True if scenario == "legitimate_unusual_time" else (timestamp.hour < 6),
        risk_label=risk_label,
        scenario_type=scenario,
        risk_reason_codes=json.dumps(reason_codes)
    )
    
    # Update State POST transaction
    m_state["total_transactions"] += 1
    m_state["total_amount"] += amount
    c_state["total_transactions"] += 1
    c_state["total_amount"] += amount
    if status == "SUCCESS": c_state["successful_transactions"] += 1
    else: c_state["failed_transactions"] += 1
    if risk_label == 1:
        m_state["risky_transactions"] += 1
        c_state["risky_transactions"] += 1
    if was_refund: c_state["refund_count"] += 1
    if was_cb: c_state["chargeback_count"] += 1
    c_state["last_transaction_time"] = timestamp
    
    return t

def generate_demo_transaction(t_id, timestamp, m_id, c_id, m_state, c_state, demo_num):
    # First, calculate pre-transaction features normally
    m_hist_risk_rate = m_state["risky_transactions"] / max(1, m_state["total_transactions"])
    c_hist_risk_rate = c_state["risky_transactions"] / max(1, c_state["total_transactions"])
    c_avg_amount = c_state["total_amount"] / max(1, c_state["total_transactions"])
    m_avg_amount = m_state["total_amount"] / max(1, m_state["total_transactions"])
    prev_success_rate = c_state["successful_transactions"] / max(1, c_state["total_transactions"])
    
    # Initialize basic fields
    amount = 40000.0
    status = "SUCCESS"
    risk_label = 0
    scenario = f"demo_{demo_num}"
    reason_codes = []
    was_refund = False
    was_cb = False
    is_new_device = False
    is_new_pi = False
    velocity_10m = 0
    velocity_1h = 0
    
    if demo_num == 1:
        # High risk signals + strong trust -> LEGITIMATE
        amount = 40000.0 # High amount anomaly
        velocity_10m = 3 # Unusual velocity
        is_new_device = True
        risk_label = 0
        scenario = "legitimate_high_value"
        reason_codes = ["amount_anomaly", "velocity_anomaly", "new_device"]
        
    elif demo_num == 2:
        # High risk signals + weak trust -> RISKY
        amount = 40000.0
        velocity_10m = 5
        is_new_device = True
        is_new_pi = True
        risk_label = 1
        scenario = "amount_velocity_device_anomaly"
        reason_codes = ["amount_anomaly", "velocity_anomaly", "new_device", "new_payment_instrument"]
        
    elif demo_num == 3:
        # Low risk + strong trust -> LEGITIMATE
        amount = 1000.0
        risk_label = 0
        scenario = "normal"
        reason_codes = []
        
    elif demo_num == 4:
        # Conflicting/missing evidence -> uncertain/labeled accordingly
        amount = 15000.0
        is_new_device = True
        # we label it as legitimate for demo purposes, but it's borderline
        risk_label = 0
        scenario = "conflicting_evidence"
        reason_codes = ["new_device", "moderate_amount_anomaly"]
        
    elif demo_num == 5:
        # Subtle suspicious behavior -> RISKY
        amount = 2500.0 # Not a huge anomaly
        is_new_pi = True
        risk_label = 1
        scenario = "subtle_risk"
        reason_codes = ["new_payment_instrument", "velocity_anomaly"]
        velocity_1h = 3
        
    t = Transaction(
        transaction_id=t_id,
        merchant_id=m_id,
        customer_id=c_id,
        timestamp=timestamp,
        amount=amount,
        currency="INR",
        payment_method="CARD",
        payment_status=status,
        device_id=f"DEV-{uuid.uuid4().hex[:8]}" if is_new_device else c_state["known_devices"][0],
        device_age_days=0 if is_new_device else 100,
        is_new_device=is_new_device,
        is_new_payment_instrument=is_new_pi,
        ip_country="IN",
        customer_country="IN",
        merchant_country="IN",
        location_distance_km=5.0,
        
        transaction_velocity_10m=velocity_10m,
        transaction_velocity_1h=velocity_1h,
        customer_transaction_count=c_state["total_transactions"],
        customer_success_count=c_state["successful_transactions"],
        customer_failed_count=c_state["failed_transactions"],
        customer_dispute_count=c_state["chargeback_count"],
        customer_average_amount=c_avg_amount,
        merchant_average_amount=m_avg_amount,
        amount_deviation_ratio=amount / max(1, c_avg_amount),
        
        customer_tenure_days=300,
        previous_success_rate=prev_success_rate,
        previous_transaction_count=c_state["total_transactions"],
        previous_dispute_count=c_state["chargeback_count"],
        
        merchant_customer_relationship_days=200,
        historical_behavior_consistency=0.9 if demo_num in [1,3] else 0.2,
        
        known_device=not is_new_device,
        known_payment_instrument=not is_new_pi,
        
        merchant_historical_risk_rate=m_hist_risk_rate,
        historical_risk_rate=c_hist_risk_rate,
        
        refund_history=c_state["refund_count"],
        chargeback_history=c_state["chargeback_count"],
        
        amount_anomaly_score=amount / max(1, m_avg_amount),
        velocity_anomaly_score=velocity_1h / 1.0,
        device_risk_indicator=1.0 if is_new_device else 0.0,
        location_anomaly_score=0.1,
        payment_instrument_risk=1.0 if is_new_pi else 0.0,
        behavior_change_score=0.8 if risk_label == 1 else 0.2,
        
        was_refunded=was_refund,
        was_chargebacked=was_cb,
        
        hour_of_day=timestamp.hour,
        is_unusual_hour=False,
        risk_label=risk_label,
        scenario_type=scenario,
        risk_reason_codes=json.dumps(reason_codes)
    )
    
    # Update State POST transaction
    m_state["total_transactions"] += 1
    m_state["total_amount"] += amount
    c_state["total_transactions"] += 1
    c_state["total_amount"] += amount
    if status == "SUCCESS": c_state["successful_transactions"] += 1
    else: c_state["failed_transactions"] += 1
    if risk_label == 1:
        m_state["risky_transactions"] += 1
        c_state["risky_transactions"] += 1
    c_state["last_transaction_time"] = timestamp
    
    return t

def main():
    args = parse_args()
    random.seed(args.seed)
    
    print(f"Initializing database...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    # Clear existing data for a clean generation
    db.query(Transaction).delete()
    db.query(Customer).delete()
    db.query(Merchant).delete()
    db.commit()
    
    print(f"Generating {args.merchants} merchants...")
    merchants, merchants_state = generate_merchants(args.merchants)
    db.add_all(merchants)
    db.commit()
    
    print(f"Generating {args.customers} customers...")
    customers, customers_state = generate_customers(args.customers)
    db.add_all(customers)
    db.commit()
    
    m_ids = list(merchants_state.keys())
    c_ids = list(customers_state.keys())
    
    # Pre-calculate chronological timeline for 90 days
    start_date = datetime.datetime.now() - datetime.timedelta(days=90)
    
    total_tx = args.transactions
    demo_count = 5
    regular_tx_count = total_tx - demo_count
    
    # To hit the target risk rate, considering demos:
    # 2 of 5 demos are risky (DEMO-RS-002, DEMO-RS-005) -> 2 risky
    # Target risky total = total_tx * args.risk_rate
    target_risky = int(total_tx * args.risk_rate)
    regular_target_risky = max(0, target_risky - 2)
    regular_risk_rate = regular_target_risky / max(1, regular_tx_count)
    
    scenarios_risky = ["amount_anomaly", "velocity_anomaly", "new_device", "subtle_risk", "failed_attempt_burst", "geographic_anomaly", "payment_instrument_change", "behavior_change", "coordinated_pattern"]
    scenarios_legit = ["normal", "legitimate_high_value", "legitimate_travel", "legitimate_new_device", "legitimate_unusual_time"]
    
    transactions = []
    
    # Demo insertion indices roughly spread out
    demo_indices = [
        int(total_tx * 0.2),
        int(total_tx * 0.4),
        int(total_tx * 0.6),
        int(total_tx * 0.8),
        int(total_tx * 0.9)
    ]
    
    current_time = start_date
    time_increment = datetime.timedelta(days=90) / total_tx
    
    print(f"Generating {total_tx} transactions chronologically...")
    
    demo_idx = 0
    actual_risky_count = 0
    
    for i in range(total_tx):
        current_time += time_increment + datetime.timedelta(seconds=random.uniform(-10, 10))
        
        # Select customer and merchant
        c_id = random.choice(c_ids)
        m_id = random.choice(m_ids)
        c_state = customers_state[c_id]
        m_state = merchants_state[m_id]
        
        if i in demo_indices:
            demo_num = demo_idx + 1
            t_id = f"DEMO-RS-00{demo_num}"
            t = generate_demo_transaction(t_id, current_time, m_id, c_id, m_state, c_state, demo_num)
            demo_idx += 1
        else:
            t_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
            if random.random() < regular_risk_rate:
                scenario = random.choice(scenarios_risky)
            else:
                scenario = random.choice(scenarios_legit)
                
            t = generate_transaction(t_id, current_time, m_id, c_id, m_state, c_state, scenario, args)
            
        if t.risk_label == 1:
            actual_risky_count += 1
            
        transactions.append(t)
        
        # Batch insert to prevent memory overflow if total_tx is huge
        if len(transactions) >= 5000:
            db.add_all(transactions)
            db.commit()
            transactions = []
            
    if transactions:
        db.add_all(transactions)
        db.commit()
        
    # Finalize state trackers to DB models for analytics
    for m in db.query(Merchant).all():
        st = merchants_state[m.merchant_id]
        m.total_transactions = st["total_transactions"]
        m.average_transaction_amount = st["total_amount"] / max(1, st["total_transactions"])
    
    for c in db.query(Customer).all():
        st = customers_state[c.customer_id]
        c.total_transactions = st["total_transactions"]
        c.successful_transactions = st["successful_transactions"]
        c.failed_transactions = st["failed_transactions"]
        c.refund_count = st["refund_count"]
        c.dispute_count = st["chargeback_count"]
        c.average_transaction_amount = st["total_amount"] / max(1, st["total_transactions"])
        
    db.commit()
    db.close()
    
    print("\nDataset generated successfully.")
    print(f"Transactions: {total_tx}")
    print(f"Customers: {args.customers}")
    print(f"Merchants: {args.merchants}")
    
    legit_count = total_tx - actual_risky_count
    print(f"\nLegitimate: {legit_count}")
    print(f"Risky: {actual_risky_count}")
    print(f"Risky percentage: {(actual_risky_count/total_tx)*100:.1f}%")
    print(f"Demo cases: {demo_idx}")

if __name__ == "__main__":
    main()
