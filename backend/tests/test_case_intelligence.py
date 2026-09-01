"""
Phase 8 — Case Intelligence Tests

Covers:
1. Priority score calculation and boundaries
2. Priority level mapping
3. Evidence ranking
4. Missing evidence actions
5. Similar case retrieval (temporal guard)
6. API endpoint
7. All 5 DEMO cases
"""
import pytest
from fastapi.testclient import TestClient
import os
import sys
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
os.environ["AI_PROVIDER"] = "mock"

from app.main import app
from app.database.session import SessionLocal
from app.models.transaction import Transaction
from app.schemas.investigation import EvidenceItem
from app.services.case_intelligence import (
    calculate_priority_score,
    priority_level,
    rank_evidence,
    build_missing_evidence_actions,
    find_similar_cases,
    build_case_intelligence,
    build_attention_summary,
)

client = TestClient(app)


# ─── Feature 1: Priority Score ───────────────────────────────────

def test_priority_score_bounds():
    """Score must always be in [0, 100]."""
    # Minimum possible scenario
    score_min = calculate_priority_score(
        ml_prob=0.0, amount=0.0,
        risk_evidence=[], trust_evidence=[
            EvidenceItem(type="t", severity="high", description="d") for _ in range(7)
        ],
        conflicting=False, missing_count=0, total_evidence_count=9,
        customer_tenure_days=730, previous_dispute_count=0, behavior_consistency=1.0,
    )
    assert 0 <= score_min <= 100

    # Maximum possible scenario
    score_max = calculate_priority_score(
        ml_prob=1.0, amount=100000,
        risk_evidence=[
            EvidenceItem(type="r", severity="high", description="d") for _ in range(6)
        ],
        trust_evidence=[],
        conflicting=True, missing_count=5, total_evidence_count=5,
        customer_tenure_days=0, previous_dispute_count=10, behavior_consistency=0.0,
    )
    assert 0 <= score_max <= 100
    assert score_max > score_min


def test_priority_level_mapping():
    assert priority_level(0) == "LOW"
    assert priority_level(24.9) == "LOW"
    assert priority_level(25) == "MEDIUM"
    assert priority_level(49.9) == "MEDIUM"
    assert priority_level(50) == "HIGH"
    assert priority_level(74.9) == "HIGH"
    assert priority_level(75) == "CRITICAL"
    assert priority_level(100) == "CRITICAL"


# ─── Feature 3: Evidence Ranking ─────────────────────────────────

def test_evidence_ranking_sorted():
    """Evidence must be sorted by importance_score descending."""
    items = [
        EvidenceItem(type="new_device", severity="medium", description="d1"),
        EvidenceItem(type="amount_anomaly", severity="high", description="d2"),
        EvidenceItem(type="velocity_anomaly", severity="medium", description="d3"),
    ]
    ranked = rank_evidence(items)
    assert ranked[0].type == "amount_anomaly"
    assert ranked[0].rank == 1
    assert ranked[-1].rank == len(ranked)
    # Scores must be monotonically non-increasing
    for i in range(len(ranked) - 1):
        assert ranked[i].importance_score >= ranked[i + 1].importance_score


def test_evidence_ranking_severity_multiplier():
    """High severity should score higher than medium for the same evidence type."""
    high = rank_evidence([EvidenceItem(type="amount_anomaly", severity="high", description="d")])
    med = rank_evidence([EvidenceItem(type="amount_anomaly", severity="medium", description="d")])
    assert high[0].importance_score > med[0].importance_score


# ─── Feature 4: Missing Evidence Actions ─────────────────────────

def test_missing_evidence_actions_well_formed():
    actions = build_missing_evidence_actions([
        "customer_confirmation_unavailable",
        "additional_authentication_logs_unavailable",
        "merchant_delivery_proof_unavailable",
    ])
    assert len(actions) == 3
    for a in actions:
        assert a.missing_info
        assert a.why_it_matters
        assert a.recommended_next_action
    assert actions[0].recommended_next_action == "REQUEST_CUSTOMER_VERIFICATION"


# ─── Feature 5: Historical Similarity ────────────────────────────

def test_similar_cases_temporal_guard():
    """No future transaction may appear in similarity results."""
    db = SessionLocal()
    # Use DEMO-RS-004 as the target
    target = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
    assert target is not None

    result = find_similar_cases(db, target)
    db.close()

    for case in result.cases:
        # Verify every returned case has a timestamp before the target
        db2 = SessionLocal()
        hist = db2.query(Transaction).filter(Transaction.transaction_id == case.transaction_id).first()
        db2.close()
        assert hist.timestamp < target.timestamp, \
            f"Temporal leakage: {case.transaction_id} ({hist.timestamp}) is not before {target.transaction_id} ({target.timestamp})"
        assert case.timestamp is not None
        assert case.similarity_reason is not None


def test_explicit_future_transaction_exclusion():
    """
    MANDATORY LEAKAGE PROTECTION TEST:
    Create a future transaction with identical features to target.
    Verify it is strictly excluded from similarity count, ranking, and statistics.
    """
    from datetime import timedelta
    db = SessionLocal()
    target = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
    assert target is not None

    # Compute baseline similarity result before adding future transaction
    baseline_result = find_similar_cases(db, target)

    # Insert a synthetic future transaction with timestamp 1 year after target
    future_time = target.timestamp + timedelta(days=365)
    future_tx = Transaction(
        transaction_id="FUTURE-TX-LEAK-TEST",
        merchant_id=target.merchant_id,
        customer_id=target.customer_id,
        timestamp=future_time,
        amount=target.amount,
        payment_method=target.payment_method,
        payment_status="SUCCESS",
        device_id=target.device_id,
        device_age_days=target.device_age_days,
        is_new_device=target.is_new_device,
        is_new_payment_instrument=target.is_new_payment_instrument,
        ip_country=target.ip_country,
        customer_country=target.customer_country,
        merchant_country=target.merchant_country,
        location_distance_km=target.location_distance_km,
        transaction_velocity_10m=target.transaction_velocity_10m,
        transaction_velocity_1h=target.transaction_velocity_1h,
        customer_transaction_count=target.customer_transaction_count + 1,
        customer_success_count=target.customer_success_count + 1,
        customer_failed_count=target.customer_failed_count,
        customer_dispute_count=target.customer_dispute_count,
        customer_average_amount=target.customer_average_amount,
        merchant_average_amount=target.merchant_average_amount,
        amount_deviation_ratio=target.amount_deviation_ratio,
        customer_tenure_days=target.customer_tenure_days + 365,
        previous_success_rate=target.previous_success_rate,
        previous_transaction_count=target.previous_transaction_count + 1,
        previous_dispute_count=target.previous_dispute_count,
        merchant_customer_relationship_days=target.merchant_customer_relationship_days + 365,
        historical_behavior_consistency=target.historical_behavior_consistency,
        known_device=target.known_device,
        known_payment_instrument=target.known_payment_instrument,
        merchant_historical_risk_rate=target.merchant_historical_risk_rate,
        historical_risk_rate=target.historical_risk_rate,
        refund_history=target.refund_history,
        chargeback_history=target.chargeback_history,
        amount_anomaly_score=target.amount_anomaly_score,
        velocity_anomaly_score=target.velocity_anomaly_score,
        device_risk_indicator=target.device_risk_indicator,
        location_anomaly_score=target.location_anomaly_score,
        payment_instrument_risk=target.payment_instrument_risk,
        behavior_change_score=target.behavior_change_score,
        was_refunded=False,
        was_chargebacked=False,
        hour_of_day=target.hour_of_day,
        is_unusual_hour=target.is_unusual_hour,
        risk_label=1,  # Intentional risky outcome to check if it alters statistics
        scenario_type="future_test",
        risk_reason_codes="[]",
    )
    try:
        db.add(future_tx)
        db.commit()

        # Re-run similarity search
        new_result = find_similar_cases(db, target)

        # 1. Future transaction MUST NOT be present in similar cases list
        returned_ids = [c.transaction_id for c in new_result.cases]
        assert "FUTURE-TX-LEAK-TEST" not in returned_ids

        # 2. Total count, legitimate count, risky count, and risky rate MUST remain strictly identical to baseline
        assert new_result.total == baseline_result.total
        assert new_result.legitimate_count == baseline_result.legitimate_count
        assert new_result.risky_count == baseline_result.risky_count
        assert new_result.historical_risky_rate_pct == baseline_result.historical_risky_rate_pct
    finally:
        db.delete(future_tx)
        db.commit()
        db.close()


def test_similar_cases_aggregation():
    """Legitimate and risky counts must sum to total."""
    db = SessionLocal()
    target = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
    result = find_similar_cases(db, target)
    db.close()
    assert result.legitimate_count + result.risky_count == result.total
    assert 0.0 <= result.historical_risky_rate_pct <= 100.0


def test_similar_cases_self_excluded():
    """The target transaction must not appear in its own similar cases."""
    db = SessionLocal()
    target = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
    result = find_similar_cases(db, target)
    db.close()
    ids = [c.transaction_id for c in result.cases]
    assert target.transaction_id not in ids


# ─── API Endpoint ────────────────────────────────────────────────

def test_api_returns_200():
    res = client.get("/api/case-intelligence/DEMO-RS-004")
    assert res.status_code == 200
    data = res.json()
    assert "case_priority_score" in data
    assert "priority_level" in data
    assert "attention_summary" in data
    assert "similar_cases" in data
    assert "ml_risk_probability" in data
    assert "historical_case_summary" in data
    assert "historical_risky_rate_pct" in data["similar_cases"]


def test_api_returns_404_for_nonexistent():
    res = client.get("/api/case-intelligence/NONEXISTENT-TX")
    assert res.status_code == 404


# ─── Demo Cases ──────────────────────────────────────────────────

def _get_intel(tx_id):
    res = client.get(f"/api/case-intelligence/{tx_id}")
    assert res.status_code == 200
    return res.json()


def test_demo_rs_001():
    data = _get_intel("DEMO-RS-001")
    assert 0 <= data["case_priority_score"] <= 100
    assert data["priority_level"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    assert data["recommended_next_step"] is not None


def test_demo_rs_002():
    data = _get_intel("DEMO-RS-002")
    assert 0 <= data["case_priority_score"] <= 100
    assert data["priority_level"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]


def test_demo_rs_003():
    data = _get_intel("DEMO-RS-003")
    assert 0 <= data["case_priority_score"] <= 100


def test_demo_rs_004_hero_case():
    """HERO CASE: Must show conflicting evidence and recommend manual review."""
    data = _get_intel("DEMO-RS-004")
    assert 0 <= data["case_priority_score"] <= 100
    assert data["conflicting_evidence"] is True
    assert data["recommended_next_step"] == "MANUAL_REVIEW"
    assert len(data["attention_summary"]) > 20
    # Must mention conflicting evidence in the summary
    assert "conflict" in data["attention_summary"].lower()
    # Must have similar cases
    assert data["similar_cases"]["total"] > 0
    # ML probability must be preserved
    assert data["ml_risk_probability"] > 0


def test_demo_rs_005():
    data = _get_intel("DEMO-RS-005")
    assert 0 <= data["case_priority_score"] <= 100
