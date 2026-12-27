"""
Lightweight deterministic synthetic data seeder for ephemeral SQLite deployments
(e.g., Render free tier when no pre-populated database file is present).
"""

import json
import random
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.models.merchant import Merchant
from app.models.customer import Customer
from app.models.transaction import Transaction


def seed_synthetic_portfolio_data(db: Session, total_transactions: int = 60) -> bool:
    """
    Populate synthetic merchants, customers, 5 curated DEMO-RS-001..005 cases,
    and background transactions only when the transactions table is empty.
    Returns True if seeding was performed, False if data already existed.
    """
    if db.query(Transaction).count() > 0:
        return False

    rng = random.Random(42)
    now = datetime(2026, 8, 29, 14, 0, 0)

    categories = ["electronics", "fashion", "grocery", "travel", "digital_goods"]
    cities = ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Pune"]
    methods = ["UPI", "CARD", "NETBANKING", "WALLET"]

    merchants = []
    for i in range(10):
        merchants.append(
            Merchant(
                merchant_id=f"M-DEMO-{i+1:03d}",
                name=f"Merchant {i+1}",
                category=categories[i % len(categories)],
                city=cities[i % len(cities)],
                state="State",
                country="IN",
                business_size="Medium",
                age_days=365 + i * 60,
                total_transactions=10,
                average_transaction_amount=1500.0 + i * 250.0,
            )
        )
    db.add_all(merchants)

    customers = []
    for i in range(15):
        age_days = 30 + i * 45
        customers.append(
            Customer(
                customer_id=f"C-DEMO-{i+1:03d}",
                age_days=age_days,
                city=cities[i % len(cities)],
                state="State",
                country="IN",
                account_created_at=now - timedelta(days=age_days),
                total_transactions=12 + i,
                successful_transactions=11 + i,
                failed_transactions=0,
                refund_count=0,
                dispute_count=0,
                average_transaction_amount=1200.0,
                device_count=1,
                known_device_count=1,
            )
        )
    db.add_all(customers)
    db.flush()

    demo_specs = [
        ("DEMO-RS-001", 2500.0, "UPI", 0, "legitimate_high_value", 320, 0.99, 0, False, False, 1.5, 1, 0.95, 0.05, 0.05, 0.05, 0.05),
        ("DEMO-RS-002", 42000.0, "CARD", 1, "amount_velocity_device_anomaly", 14, 0.65, 2, True, True, 9.5, 8, 0.20, 0.92, 0.90, 0.88, 0.80),
        ("DEMO-RS-003", 950.0, "UPI", 0, "normal", 210, 0.98, 0, False, False, 1.1, 1, 0.94, 0.04, 0.03, 0.04, 0.05),
        ("DEMO-RS-004", 18500.0, "CARD", 0, "conflicting_evidence", 365, 0.99, 0, False, True, 6.2, 5, 0.35, 0.85, 0.70, 0.15, 0.10),
        ("DEMO-RS-005", 29000.0, "NETBANKING", 1, "subtle_risk", 25, 0.75, 1, True, True, 7.4, 6, 0.28, 0.82, 0.75, 0.80, 0.60),
    ]

    txs = []
    for idx, spec in enumerate(demo_specs):
        (
            t_id, amt, pm, label, scen, tenure, succ_rate, disp,
            new_dev, new_inst, amt_dev, vel_1h, consistency,
            amt_anom, vel_anom, dev_risk, loc_anom,
        ) = spec
        m = merchants[idx % len(merchants)]
        c = customers[idx % len(customers)]
        ts = now - timedelta(hours=(len(demo_specs) - idx) * 6)
        txs.append(
            Transaction(
                transaction_id=t_id,
                merchant_id=m.merchant_id,
                customer_id=c.customer_id,
                timestamp=ts,
                amount=amt,
                currency="INR",
                payment_method=pm,
                payment_status="SUCCESS",
                device_id=f"DEV-DEMO-{idx+1:03d}",
                device_age_days=2 if new_dev else 240,
                is_new_device=new_dev,
                is_new_payment_instrument=new_inst,
                ip_country="IN",
                customer_country="IN",
                merchant_country="IN",
                location_distance_km=420.0 if loc_anom > 0.5 else 4.0,
                transaction_velocity_10m=max(1, vel_1h // 2),
                transaction_velocity_1h=vel_1h,
                customer_transaction_count=30 if tenure > 100 else 4,
                customer_success_count=29 if tenure > 100 else 3,
                customer_failed_count=0 if disp == 0 else 1,
                customer_dispute_count=disp,
                customer_average_amount=2200.0,
                merchant_average_amount=2500.0,
                amount_deviation_ratio=amt_dev,
                customer_tenure_days=tenure,
                previous_success_rate=succ_rate,
                previous_transaction_count=28 if tenure > 100 else 3,
                previous_dispute_count=disp,
                merchant_customer_relationship_days=180 if tenure > 100 else 5,
                historical_behavior_consistency=consistency,
                known_device=not new_dev,
                known_payment_instrument=not new_inst,
                merchant_historical_risk_rate=0.05,
                historical_risk_rate=0.02 if disp == 0 else 0.25,
                refund_history=0,
                chargeback_history=disp,
                amount_anomaly_score=amt_anom,
                velocity_anomaly_score=vel_anom,
                device_risk_indicator=dev_risk,
                location_anomaly_score=loc_anom,
                payment_instrument_risk=0.75 if new_inst else 0.08,
                behavior_change_score=1.0 - consistency,
                hour_of_day=ts.hour,
                is_unusual_hour=ts.hour < 5,
                risk_label=label,
                scenario_type=scen,
                risk_reason_codes=json.dumps([scen]),
            )
        )

    bg_count = max(0, total_transactions - len(demo_specs))
    for i in range(bg_count):
        m = merchants[i % len(merchants)]
        c = customers[i % len(customers)]
        is_risky = (i % 7 == 0)
        ts = now - timedelta(hours=rng.randint(1, 24 * 14))
        amt = round(rng.uniform(4500, 28000) if is_risky else rng.uniform(250, 3500), 2)
        txs.append(
            Transaction(
                transaction_id=f"TXN-SEED-{i+1:04d}",
                merchant_id=m.merchant_id,
                customer_id=c.customer_id,
                timestamp=ts,
                amount=amt,
                currency="INR",
                payment_method=methods[i % len(methods)],
                payment_status="SUCCESS",
                device_id=f"DEV-SEED-{i%10:03d}",
                device_age_days=3 if is_risky else 180,
                is_new_device=is_risky,
                is_new_payment_instrument=is_risky,
                ip_country="IN",
                customer_country="IN",
                merchant_country="IN",
                location_distance_km=250.0 if is_risky else 6.0,
                transaction_velocity_10m=4 if is_risky else 1,
                transaction_velocity_1h=6 if is_risky else 1,
                customer_transaction_count=15,
                customer_success_count=14,
                customer_failed_count=1 if is_risky else 0,
                customer_dispute_count=0,
                customer_average_amount=1500.0,
                merchant_average_amount=1800.0,
                amount_deviation_ratio=4.5 if is_risky else 1.1,
                customer_tenure_days=20 if is_risky else 240,
                previous_success_rate=0.80 if is_risky else 0.98,
                previous_transaction_count=14,
                previous_dispute_count=0,
                merchant_customer_relationship_days=5 if is_risky else 90,
                historical_behavior_consistency=0.30 if is_risky else 0.92,
                known_device=not is_risky,
                known_payment_instrument=not is_risky,
                merchant_historical_risk_rate=0.05,
                historical_risk_rate=0.05,
                refund_history=0,
                chargeback_history=0,
                amount_anomaly_score=0.78 if is_risky else 0.08,
                velocity_anomaly_score=0.72 if is_risky else 0.05,
                device_risk_indicator=0.75 if is_risky else 0.04,
                location_anomaly_score=0.45 if is_risky else 0.03,
                payment_instrument_risk=0.65 if is_risky else 0.05,
                behavior_change_score=0.70 if is_risky else 0.08,
                hour_of_day=ts.hour,
                is_unusual_hour=ts.hour < 5,
                risk_label=1 if is_risky else 0,
                scenario_type="amount_anomaly" if is_risky else "normal",
                risk_reason_codes=json.dumps(["amount_anomaly"] if is_risky else []),
            )
        )

    db.add_all(txs)
    db.commit()
    return True
