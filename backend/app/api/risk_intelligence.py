from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.risk_intelligence import (
    OverviewMetricsResponse,
    TrendsResponse,
    SignalsResponse,
    MerchantsResponse,
    CustomersResponse,
    AIvsHumanResponse,
    EmergingPatternsResponse,
)
from app.services.risk_intelligence import (
    get_portfolio_overview,
    get_time_series_trends,
    get_signal_analytics,
    get_merchant_risk_analytics,
    get_customer_pattern_analytics,
    get_ai_vs_human_analytics,
    get_emerging_risk_patterns,
)
from app.auth.dependencies import require_role
from app.models.user import User, UserRole

router = APIRouter(prefix="/risk-intelligence", tags=["risk-intelligence"])


@router.get("/overview", response_model=OverviewMetricsResponse)
def read_overview(
    period_days: Optional[int] = Query(None, description="Time period filter (e.g. 7, 30, 90)"),
    merchant_id: Optional[str] = Query(None, description="Optional merchant filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_MANAGER)),
):
    """GET /api/risk-intelligence/overview — Portfolio-level risk metrics overview."""
    return get_portfolio_overview(db, period_days, merchant_id)


@router.get("/trends", response_model=TrendsResponse)
def read_trends(
    period_days: Optional[int] = Query(30, description="Time period filter (e.g. 7, 30, 90)"),
    merchant_id: Optional[str] = Query(None, description="Optional merchant filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_MANAGER)),
):
    """GET /api/risk-intelligence/trends — Time-series risk activity trends."""
    return get_time_series_trends(db, period_days, merchant_id)


@router.get("/signals", response_model=SignalsResponse)
def read_signals(
    period_days: Optional[int] = Query(None, description="Time period filter"),
    merchant_id: Optional[str] = Query(None, description="Optional merchant filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_MANAGER)),
):
    """GET /api/risk-intelligence/signals — Risk vs Trust evidence breakdown and conflicting cases."""
    return get_signal_analytics(db, period_days, merchant_id)


@router.get("/merchants", response_model=MerchantsResponse)
def read_merchants(
    period_days: Optional[int] = Query(None, description="Time period filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_MANAGER)),
):
    """GET /api/risk-intelligence/merchants — Merchant-level risk pattern intelligence."""
    return get_merchant_risk_analytics(db, period_days)


@router.get("/customers", response_model=CustomersResponse)
def read_customers(
    period_days: Optional[int] = Query(None, description="Time period filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_MANAGER)),
):
    """GET /api/risk-intelligence/customers — Customer behavior pattern analytics."""
    return get_customer_pattern_analytics(db, period_days)


@router.get("/ai-vs-human", response_model=AIvsHumanResponse)
def read_ai_vs_human(
    period_days: Optional[int] = Query(None, description="Time period filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_MANAGER)),
):
    """GET /api/risk-intelligence/ai-vs-human — AI vs Human decision agreement & outcome distributions."""
    return get_ai_vs_human_analytics(db, period_days)


@router.get("/emerging-patterns", response_model=EmergingPatternsResponse)
def read_emerging_patterns(
    period_days: int = Query(30, description="Comparison window in days"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_MANAGER)),
):
    """GET /api/risk-intelligence/emerging-patterns — Statistical comparison alerts between current vs previous period."""
    return get_emerging_risk_patterns(db, period_days)
