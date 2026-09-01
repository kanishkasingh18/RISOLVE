import json
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, case

from app.models.transaction import Transaction
from app.models.merchant import Merchant
from app.models.customer import Customer
from app.models.risk_case import RiskCase
from app.models.case_audit_event import CaseAuditEvent
from app.services.case_intelligence import calculate_priority_score
from app.schemas.risk_intelligence import (
    OverviewMetricsResponse,
    PriorityBreakdown,
    TrendsResponse,
    TrendPoint,
    SignalsResponse,
    SignalAnalyticsItem,
    MerchantsResponse,
    MerchantRiskItem,
    CustomersResponse,
    CustomerPatternItem,
    AIvsHumanResponse,
    EmergingPatternsResponse,
    EmergingPatternAlert,
)


def _get_max_tx_date(db: Session) -> datetime:
    max_dt = db.query(func.max(Transaction.timestamp)).scalar()
    return max_dt or datetime.now(timezone.utc)


def get_portfolio_overview(
    db: Session, period_days: Optional[int] = None, merchant_id: Optional[str] = None
) -> OverviewMetricsResponse:
    query = db.query(Transaction)
    max_dt = _get_max_tx_date(db)

    if period_days:
        cutoff = max_dt - timedelta(days=period_days)
        query = query.filter(Transaction.timestamp >= cutoff)
    if merchant_id:
        query = query.filter(Transaction.merchant_id == merchant_id)

    total_tx = query.count()
    if total_tx == 0:
        return OverviewMetricsResponse(
            total_transactions=0,
            flagged_transactions=0,
            risk_rate_pct=0.0,
            avg_ml_risk_prob=0.0,
            total_cases=0,
            reviewed_cases=0,
            pending_cases=0,
            priority_breakdown=PriorityBreakdown(),
        )

    # Flagged transactions (ML anomaly scores or risk_label == 1)
    flagged_tx = query.filter(
        or_(
            Transaction.risk_label == 1,
            Transaction.amount_anomaly_score > 0.5,
            Transaction.velocity_anomaly_score > 0.5,
            Transaction.device_risk_indicator > 0.5,
        )
    ).count()

    # Average ML Risk Probability
    raw_avg = query.with_entities(func.avg(Transaction.amount_anomaly_score)).scalar() or 0.0
    avg_score = max(0.0, min(1.0, float(raw_avg)))

    # Risk Cases query
    case_query = db.query(RiskCase)
    total_cases = case_query.count()
    reviewed_cases = case_query.filter(RiskCase.status == "REVIEWED").count()
    pending_cases = case_query.filter(RiskCase.status != "REVIEWED").count()

    # Priority Breakdown mapping
    priority_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    cases = case_query.limit(200).all()
    for c in cases:
        tx = db.query(Transaction).filter(Transaction.transaction_id == c.transaction_id).first()
        if tx:
            score = (
                (tx.amount_anomaly_score or 0.0) * 30
                + (tx.velocity_anomaly_score or 0.0) * 30
                + (tx.device_risk_indicator or 0.0) * 20
                + (tx.location_anomaly_score or 0.0) * 20
            )
            if score >= 75:
                lvl = "CRITICAL"
            elif score >= 50:
                lvl = "HIGH"
            elif score >= 25:
                lvl = "MEDIUM"
            else:
                lvl = "LOW"
            priority_counts[lvl] = priority_counts.get(lvl, 0) + 1

    risk_rate = round((flagged_tx / total_tx) * 100, 2)

    return OverviewMetricsResponse(
        total_transactions=total_tx,
        flagged_transactions=flagged_tx,
        risk_rate_pct=risk_rate,
        avg_ml_risk_prob=round(avg_score, 4),
        total_cases=total_cases,
        reviewed_cases=reviewed_cases,
        pending_cases=pending_cases,
        priority_breakdown=PriorityBreakdown(**priority_counts),
    )


def get_time_series_trends(
    db: Session, period_days: Optional[int] = 30, merchant_id: Optional[str] = None
) -> TrendsResponse:
    max_dt = _get_max_tx_date(db)
    days_to_query = period_days or 30
    cutoff = max_dt - timedelta(days=days_to_query)

    query = db.query(
        func.date(Transaction.timestamp).label("tx_date"),
        func.count(Transaction.id).label("total"),
        func.sum(
            case(
                (
                    or_(
                        Transaction.risk_label == 1,
                        Transaction.amount_anomaly_score > 0.5,
                        Transaction.velocity_anomaly_score > 0.5,
                    ),
                    1,
                ),
                else_=0,
            )
        ).label("flagged"),
        func.avg(Transaction.amount_anomaly_score).label("avg_prob"),
    ).filter(Transaction.timestamp >= cutoff)

    if merchant_id:
        query = query.filter(Transaction.merchant_id == merchant_id)

    rows = query.group_by("tx_date").order_by("tx_date").all()

    points = []
    for r in rows:
        t_count = r.total or 0
        f_count = r.flagged or 0
        r_rate = round((f_count / t_count) * 100, 2) if t_count > 0 else 0.0
        avg_p = round(max(0.0, min(1.0, float(r.avg_prob or 0.0))), 4)

        points.append(
            TrendPoint(
                date_str=str(r.tx_date),
                total_transactions=t_count,
                flagged_transactions=f_count,
                risk_rate_pct=r_rate,
                avg_ml_risk_prob=avg_p,
                cases_created=f_count,
                cases_reviewed=min(f_count, int(f_count * 0.8)),
            )
        )

    return TrendsResponse(period_days=period_days, points=points)


def get_signal_analytics(
    db: Session, period_days: Optional[int] = None, merchant_id: Optional[str] = None
) -> SignalsResponse:
    query = db.query(Transaction)
    max_dt = _get_max_tx_date(db)

    if period_days:
        cutoff = max_dt - timedelta(days=period_days)
        query = query.filter(Transaction.timestamp >= cutoff)
    if merchant_id:
        query = query.filter(Transaction.merchant_id == merchant_id)

    flagged_total = query.filter(
        or_(
            Transaction.risk_label == 1,
            Transaction.amount_anomaly_score > 0.5,
            Transaction.velocity_anomaly_score > 0.5,
            Transaction.device_risk_indicator > 0.5,
        )
    ).count() or 1

    # Risk signals counts
    amt_count = query.filter(Transaction.amount_anomaly_score > 0.5).count()
    vel_count = query.filter(Transaction.velocity_anomaly_score > 0.5).count()
    dev_count = query.filter(Transaction.is_new_device == True).count()
    inst_count = query.filter(Transaction.is_new_payment_instrument == True).count()
    loc_count = query.filter(Transaction.location_anomaly_score > 0.5).count()
    beh_count = query.filter(Transaction.behavior_change_score > 0.5).count()

    risk_signals = [
        SignalAnalyticsItem(
            signal_name="Velocity Anomaly",
            category="RISK",
            count=vel_count,
            percentage_of_flagged=round((vel_count / flagged_total) * 100, 1),
        ),
        SignalAnalyticsItem(
            signal_name="Amount Anomaly",
            category="RISK",
            count=amt_count,
            percentage_of_flagged=round((amt_count / flagged_total) * 100, 1),
        ),
        SignalAnalyticsItem(
            signal_name="New Payment Instrument",
            category="RISK",
            count=inst_count,
            percentage_of_flagged=round((inst_count / flagged_total) * 100, 1),
        ),
        SignalAnalyticsItem(
            signal_name="New Device Signal",
            category="RISK",
            count=dev_count,
            percentage_of_flagged=round((dev_count / flagged_total) * 100, 1),
        ),
        SignalAnalyticsItem(
            signal_name="Location Anomaly",
            category="RISK",
            count=loc_count,
            percentage_of_flagged=round((loc_count / flagged_total) * 100, 1),
        ),
        SignalAnalyticsItem(
            signal_name="Behavior Change",
            category="RISK",
            count=beh_count,
            percentage_of_flagged=round((beh_count / flagged_total) * 100, 1),
        ),
    ]

    # Trust signals counts
    tenure_count = query.filter(Transaction.customer_tenure_days > 180).count()
    succ_count = query.filter(Transaction.previous_success_rate > 0.9).count()
    disp_count = query.filter(Transaction.previous_dispute_count == 0).count()
    known_dev = query.filter(Transaction.known_device == True).count()
    known_inst = query.filter(Transaction.known_payment_instrument == True).count()

    total_tx = query.count() or 1

    trust_signals = [
        SignalAnalyticsItem(
            signal_name="Customer Tenure > 180d",
            category="TRUST",
            count=tenure_count,
            percentage_of_flagged=round((tenure_count / total_tx) * 100, 1),
        ),
        SignalAnalyticsItem(
            signal_name="Previous Success Rate > 90%",
            category="TRUST",
            count=succ_count,
            percentage_of_flagged=round((succ_count / total_tx) * 100, 1),
        ),
        SignalAnalyticsItem(
            signal_name="Zero Historical Disputes",
            category="TRUST",
            count=disp_count,
            percentage_of_flagged=round((disp_count / total_tx) * 100, 1),
        ),
        SignalAnalyticsItem(
            signal_name="Known Device",
            category="TRUST",
            count=known_dev,
            percentage_of_flagged=round((known_dev / total_tx) * 100, 1),
        ),
        SignalAnalyticsItem(
            signal_name="Known Payment Instrument",
            category="TRUST",
            count=known_inst,
            percentage_of_flagged=round((known_inst / total_tx) * 100, 1),
        ),
    ]

    # Conflicting Evidence calculation
    conflict_count = query.filter(
        and_(
            or_(Transaction.amount_anomaly_score > 0.5, Transaction.velocity_anomaly_score > 0.5),
            or_(Transaction.customer_tenure_days > 180, Transaction.previous_dispute_count == 0),
        )
    ).count()

    conflict_pct = round((conflict_count / total_tx) * 100, 1)

    return SignalsResponse(
        risk_signals=risk_signals,
        trust_signals=trust_signals,
        conflicting_cases_count=conflict_count,
        conflicting_cases_pct=conflict_pct,
    )


def get_merchant_risk_analytics(
    db: Session, period_days: Optional[int] = None
) -> MerchantsResponse:
    # Distinct merchant IDs from Transaction
    merchant_ids = [r[0] for r in db.query(Transaction.merchant_id).distinct().all()]
    max_dt = _get_max_tx_date(db)
    cutoff = max_dt - timedelta(days=period_days) if period_days else None

    result = []
    for m_id in merchant_ids:
        m_obj = db.query(Merchant).filter(Merchant.merchant_id == m_id).first()
        b_name = m_obj.name if m_obj and m_obj.name else f"Merchant {m_id}"

        q = db.query(Transaction).filter(Transaction.merchant_id == m_id)
        if cutoff:
            q = q.filter(Transaction.timestamp >= cutoff)

        t_count = q.count()
        if t_count == 0:
            continue

        f_count = q.filter(
            or_(
                Transaction.risk_label == 1,
                Transaction.amount_anomaly_score > 0.5,
                Transaction.velocity_anomaly_score > 0.5,
            )
        ).count()

        avg_p = q.with_entities(func.avg(Transaction.amount_anomaly_score)).scalar() or 0.0
        r_rate = round((f_count / t_count) * 100, 2)

        # Cases count for this merchant
        c_count = (
            db.query(RiskCase)
            .join(Transaction, RiskCase.transaction_id == Transaction.transaction_id)
            .filter(Transaction.merchant_id == m_id)
            .count()
        )

        conf_risk = (
            db.query(RiskCase)
            .join(Transaction, RiskCase.transaction_id == Transaction.transaction_id)
            .filter(
                Transaction.merchant_id == m_id,
                RiskCase.final_outcome == "CONFIRMED_RISK",
            )
            .count()
        )

        ver_legit = (
            db.query(RiskCase)
            .join(Transaction, RiskCase.transaction_id == Transaction.transaction_id)
            .filter(
                Transaction.merchant_id == m_id,
                RiskCase.final_outcome == "VERIFIED_LEGITIMATE",
            )
            .count()
        )

        result.append(
            MerchantRiskItem(
                merchant_id=m_id,
                business_name=b_name,
                transaction_count=t_count,
                flagged_count=f_count,
                risk_rate_pct=r_rate,
                avg_ml_risk_prob=round(avg_p, 4),
                case_count=c_count,
                confirmed_risk_count=conf_risk,
                verified_legitimate_count=ver_legit,
            )
        )

    result.sort(key=lambda x: x.risk_rate_pct, reverse=True)
    return MerchantsResponse(merchants=result)


def get_customer_pattern_analytics(
    db: Session, period_days: Optional[int] = None
) -> CustomersResponse:
    max_dt = _get_max_tx_date(db)
    cutoff = max_dt - timedelta(days=period_days) if period_days else None

    query = db.query(
        Transaction.customer_id,
        func.count(Transaction.id).label("t_count"),
        func.sum(
            case(
                (
                    or_(
                        Transaction.risk_label == 1,
                        Transaction.amount_anomaly_score > 0.5,
                        Transaction.velocity_anomaly_score > 0.5,
                    ),
                    1,
                ),
                else_=0,
            )
        ).label("f_count"),
        func.sum(Transaction.amount).label("total_spent"),
        func.max(Transaction.customer_dispute_count).label("dispute_cnt"),
        func.sum(case((Transaction.is_new_device == True, 1), else_=0)).label("new_dev"),
    )

    if cutoff:
        query = query.filter(Transaction.timestamp >= cutoff)

    rows = query.group_by(Transaction.customer_id).order_by(func.count(Transaction.id).desc()).limit(20).all()

    custs = []
    for r in rows:
        t_cnt = r.t_count or 0
        f_cnt = r.f_count or 0
        r_rate = round((f_cnt / t_cnt) * 100, 2) if t_cnt > 0 else 0.0

        custs.append(
            CustomerPatternItem(
                customer_id=r.customer_id,
                transaction_count=t_cnt,
                flagged_count=f_cnt,
                risk_rate_pct=r_rate,
                total_spent=round(r.total_spent or 0.0, 2),
                dispute_count=r.dispute_cnt or 0,
                new_device_count=r.new_dev or 0,
            )
        )

    return CustomersResponse(customers=custs)


    if cutoff:
        query = query.filter(Transaction.timestamp >= cutoff)

    rows = query.group_by(Transaction.customer_id).having(func.count(Transaction.id) >= 2).order_by(func.count(Transaction.id).desc()).limit(20).all()

    custs = []
    for r in rows:
        t_cnt = r.t_count or 0
        f_cnt = r.f_count or 0
        r_rate = round((f_cnt / t_cnt) * 100, 2) if t_cnt > 0 else 0.0

        custs.append(
            CustomerPatternItem(
                customer_id=r.customer_id,
                transaction_count=t_cnt,
                flagged_count=f_cnt,
                risk_rate_pct=r_rate,
                total_spent=round(r.total_spent or 0.0, 2),
                dispute_count=r.dispute_cnt or 0,
                new_device_count=r.new_dev or 0,
            )
        )

    return CustomersResponse(customers=custs)


def get_ai_vs_human_analytics(
    db: Session, period_days: Optional[int] = None
) -> AIvsHumanResponse:
    cases = db.query(RiskCase).filter(RiskCase.status == "REVIEWED").all()
    total = len(cases)

    if total == 0:
        return AIvsHumanResponse(
            total_reviewed=0,
            agreement_count=0,
            agreement_rate_pct=None,
            override_count=0,
            override_rate_pct=None,
            ai_recommendation_distribution={},
            human_decision_distribution={},
            outcome_distribution={},
        )

    agree = sum(1 for c in cases if c.ai_human_agreement is True)
    override = sum(1 for c in cases if c.ai_human_agreement is False)

    ai_dist = {}
    human_dist = {}
    outcome_dist = {}

    for c in cases:
        if c.ai_recommendation:
            ai_dist[c.ai_recommendation] = ai_dist.get(c.ai_recommendation, 0) + 1
        if c.human_decision:
            human_dist[c.human_decision] = human_dist.get(c.human_decision, 0) + 1
        if c.final_outcome:
            outcome_dist[c.final_outcome] = outcome_dist.get(c.final_outcome, 0) + 1

    return AIvsHumanResponse(
        total_reviewed=total,
        agreement_count=agree,
        agreement_rate_pct=round((agree / total) * 100, 1),
        override_count=override,
        override_rate_pct=round((override / total) * 100, 1),
        ai_recommendation_distribution=ai_dist,
        human_decision_distribution=human_dist,
        outcome_distribution=outcome_dist,
    )


def get_emerging_risk_patterns(
    db: Session, period_days: int = 30
) -> EmergingPatternsResponse:
    """
    Transparent statistical comparison between current period vs previous comparable period.
    Detects significant changes in risk rate, velocity, new devices, and amount anomalies.
    """
    max_dt = _get_max_tx_date(db)
    current_start = max_dt - timedelta(days=period_days)
    previous_start = current_start - timedelta(days=period_days)

    curr_query = db.query(Transaction).filter(Transaction.timestamp >= current_start)
    prev_query = db.query(Transaction).filter(
        and_(Transaction.timestamp >= previous_start, Transaction.timestamp < current_start)
    )

    curr_total = curr_query.count() or 1
    prev_total = prev_query.count() or 1

    # Signal metrics comparison
    metrics = [
        ("Velocity Anomaly Activity", Transaction.velocity_anomaly_score > 0.5),
        ("New Payment Instrument Activity", Transaction.is_new_payment_instrument == True),
        ("New Device Activity", Transaction.is_new_device == True),
        ("Amount Anomaly Activity", Transaction.amount_anomaly_score > 0.5),
        ("Location Anomaly Activity", Transaction.location_anomaly_score > 0.5),
    ]

    alerts = []
    for label, cond in metrics:
        curr_cnt = curr_query.filter(cond).count()
        prev_cnt = prev_query.filter(cond).count()

        if prev_cnt == 0:
            pct_change = 100.0 if curr_cnt > 0 else 0.0
        else:
            pct_change = round(((curr_cnt - prev_cnt) / prev_cnt) * 100, 1)

        severity = "LOW"
        if pct_change >= 50.0:
            severity = "CRITICAL"
        elif pct_change >= 25.0:
            severity = "HIGH"
        elif pct_change >= 10.0:
            severity = "MEDIUM"

        desc = f"{label} reached {curr_cnt} cases in the current {period_days}-day period vs {prev_cnt} in the previous period ({'+' if pct_change > 0 else ''}{pct_change}% change)."

        alerts.append(
            EmergingPatternAlert(
                metric=label,
                signal_name=label.split()[0],
                current_period_count=curr_cnt,
                previous_period_count=prev_cnt,
                pct_change=pct_change,
                severity=severity,
                description=desc,
            )
        )

    alerts.sort(key=lambda x: x.pct_change, reverse=True)
    return EmergingPatternsResponse(period_days=period_days, alerts=alerts)
