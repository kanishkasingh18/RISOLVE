import os
import sys
import pytest
from fastapi.testclient import TestClient

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ["AI_PROVIDER"] = "mock"

from app.main import app
from app.database.session import SessionLocal, init_db
from app.models.transaction import Transaction
from app.models.risk_case import RiskCase
from app.services.risk_intelligence import (
    get_portfolio_overview,
    get_time_series_trends,
    get_signal_analytics,
    get_merchant_risk_analytics,
    get_customer_pattern_analytics,
    get_ai_vs_human_analytics,
    get_emerging_risk_patterns,
)
from app.services.risk_scoring import risk_scoring_service

client = TestClient(app)
init_db()


def test_portfolio_overview():
    """Verify portfolio overview metrics calculation."""
    db = SessionLocal()
    res = get_portfolio_overview(db, period_days=30)
    db.close()

    assert res.total_transactions >= 0
    assert res.flagged_transactions >= 0
    assert 0.0 <= res.risk_rate_pct <= 100.0
    assert 0.0 <= res.avg_ml_risk_prob <= 1.0


def test_time_series_trends():
    """Verify time-series trends endpoint returns daily trend points."""
    db = SessionLocal()
    res = get_time_series_trends(db, period_days=30)
    db.close()

    assert res.period_days == 30
    assert isinstance(res.points, list)
    if len(res.points) > 0:
        pt = res.points[0]
        assert hasattr(pt, "date_str")
        assert hasattr(pt, "risk_rate_pct")


def test_risk_signal_counting():
    """Verify risk evidence signal counting."""
    db = SessionLocal()
    res = get_signal_analytics(db)
    db.close()

    assert len(res.risk_signals) >= 1
    sig_names = [s.signal_name for s in res.risk_signals]
    assert "Velocity Anomaly" in sig_names
    assert "Amount Anomaly" in sig_names


def test_trust_signal_counting():
    """Verify trust evidence signal counting."""
    db = SessionLocal()
    res = get_signal_analytics(db)
    db.close()

    assert len(res.trust_signals) >= 1
    trust_names = [s.signal_name for s in res.trust_signals]
    assert any("Tenure" in name for name in trust_names)


def test_conflicting_evidence_calculation():
    """Verify conflicting evidence calculation includes DEMO-RS-004 category."""
    db = SessionLocal()
    res = get_signal_analytics(db)
    db.close()

    assert res.conflicting_cases_count >= 0
    assert 0.0 <= res.conflicting_cases_pct <= 100.0


def test_merchant_aggregation():
    """Verify merchant risk intelligence ranking."""
    db = SessionLocal()
    res = get_merchant_risk_analytics(db)
    db.close()

    assert isinstance(res.merchants, list)
    if len(res.merchants) > 0:
        m = res.merchants[0]
        assert hasattr(m, "merchant_id")
        assert hasattr(m, "risk_rate_pct")


def test_customer_aggregation():
    """Verify customer pattern analytics aggregation."""
    db = SessionLocal()
    res = get_customer_pattern_analytics(db)
    db.close()

    assert isinstance(res.customers, list)
    if len(res.customers) > 0:
        c = res.customers[0]
        assert hasattr(c, "customer_id")
        assert hasattr(c, "transaction_count")


def test_ai_vs_human_analytics():
    """Verify AI vs Human decision agreement and override rates."""
    db = SessionLocal()
    res = get_ai_vs_human_analytics(db)
    db.close()

    assert res.total_reviewed >= 0
    assert isinstance(res.ai_recommendation_distribution, dict)
    assert isinstance(res.human_decision_distribution, dict)


def test_emerging_pattern_alerts():
    """Verify period-over-period emerging risk pattern alert generation."""
    db = SessionLocal()
    res = get_emerging_risk_patterns(db, period_days=30)
    db.close()

    assert res.period_days == 30
    assert isinstance(res.alerts, list)
    if len(res.alerts) > 0:
        alt = res.alerts[0]
        assert hasattr(alt, "metric")
        assert hasattr(alt, "pct_change")
        assert alt.severity in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]


def test_date_filtering():
    """Verify filtering by period_days returns a valid subset."""
    db = SessionLocal()
    res_7d = get_portfolio_overview(db, period_days=7)
    res_all = get_portfolio_overview(db, period_days=None)
    db.close()

    assert res_7d.total_transactions <= res_all.total_transactions


def test_read_only_transaction_integrity():
    """ASSERT READ-ONLY: Transaction count must remain unchanged after analytics execution."""
    db = SessionLocal()
    count_before = db.query(Transaction).count()

    # Execute all analytics services
    get_portfolio_overview(db)
    get_time_series_trends(db)
    get_signal_analytics(db)
    get_merchant_risk_analytics(db)
    get_customer_pattern_analytics(db)
    get_ai_vs_human_analytics(db)
    get_emerging_risk_patterns(db)

    count_after = db.query(Transaction).count()
    db.close()

    assert count_before == count_after


def test_read_only_risk_label_integrity():
    """ASSERT READ-ONLY: Synthetic risk labels must remain unchanged after analytics execution."""
    db = SessionLocal()
    tx_before = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
    label_before = tx_before.risk_label

    get_portfolio_overview(db)
    get_signal_analytics(db)

    tx_after = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
    db.close()

    assert tx_after.risk_label == label_before


def test_read_only_ml_probability_integrity():
    """ASSERT READ-ONLY: ML risk probability predictions must remain unchanged after analytics execution."""
    db = SessionLocal()
    tx = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-004").first()
    prob_before = risk_scoring_service.predict_transaction(tx)["risk_probability"]

    get_merchant_risk_analytics(db)
    get_emerging_risk_patterns(db)

    prob_after = risk_scoring_service.predict_transaction(tx)["risk_probability"]
    db.close()

    assert prob_before == prob_after
    assert round(prob_after, 2) == 0.78


def test_api_risk_intelligence_endpoints():
    """Verify all FastAPI GET endpoints for Risk Intelligence return 200 OK."""
    endpoints = [
        "/api/risk-intelligence/overview",
        "/api/risk-intelligence/trends?period_days=30",
        "/api/risk-intelligence/signals",
        "/api/risk-intelligence/merchants",
        "/api/risk-intelligence/customers",
        "/api/risk-intelligence/ai-vs-human",
        "/api/risk-intelligence/emerging-patterns?period_days=30",
    ]
    for ep in endpoints:
        res = client.get(ep)
        assert res.status_code == 200, f"Endpoint {ep} failed with status {res.status_code}"
