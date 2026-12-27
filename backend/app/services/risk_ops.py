import json
from datetime import datetime, timezone
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.risk_case import RiskCase
from app.models.case_audit_event import CaseAuditEvent
from app.models.transaction import Transaction
from app.schemas.risk_ops import (
    HumanDecisionRequest,
    FinalOutcomeRequest,
    FeedbackRequest,
    RiskOpsAnalyticsResponse,
    PotentialCaseDetail,
    HumanDecisionEnum,
    FinalOutcomeEnum,
    OverrideReasonEnum,
)
from app.services.cases import get_or_create_case
from app.services.investigation import build_investigation_case
from app.services.risk_reasoning import reason_about_case
from app.services.case_intelligence import build_case_intelligence
from app.events.publisher import publish_event_sync
from app.events.schemas import EventType, EventSeverity



def log_audit_event(
    db: Session,
    transaction_id: str,
    event_type: str,
    actor_type: str,
    description: str,
    case_id: Optional[int] = None,
    actor_id: Optional[str] = None,
) -> CaseAuditEvent:
    """Append-only audit trail logger."""
    if case_id is None:
        case = db.query(RiskCase).filter(RiskCase.transaction_id == transaction_id).first()
        if case:
            case_id = case.id

    event = CaseAuditEvent(
        case_id=case_id,
        transaction_id=transaction_id,
        event_type=event_type,
        actor_type=actor_type,
        actor_id=actor_id,
        description=description,
        event_timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def _get_decision_bucket(action_str: str) -> str:
    """Normalize decision / recommendation string into canonical bucket for agreement check."""
    if not action_str:
        return "UNKNOWN"
    act = action_str.upper()
    if "ALLOW" in act or "LOW_RISK" in act:
        return "ALLOW"
    if "VERIF" in act or "LOGS" in act:
        return "REQUEST_VERIFICATION"
    if "REVIEW" in act or "HOLD" in act:
        return "MANUAL_REVIEW"
    if "ESCALATE" in act:
        return "ESCALATE"
    if "CONFIRM" in act or "HIGH_RISK" in act or "BLOCK" in act:
        return "CONFIRM_RISK"
    return act


def record_human_decision(
    db: Session, transaction_id: str, payload: HumanDecisionRequest, reviewer_id: Optional[str] = "Demo Reviewer"
) -> RiskCase:
    """Record human review decision and evaluate agreement/override status."""
    case = get_or_create_case(db, transaction_id)
    actual_reviewer = reviewer_id or getattr(payload, "reviewer_id", None) or "Demo Reviewer"

    # Validate decision enum
    if payload.human_decision not in [e.value for e in HumanDecisionEnum]:
        raise ValueError(f"Invalid human_decision: {payload.human_decision}")

    # Fetch Phase 4 reasoning recommendation
    investigation = build_investigation_case(db, transaction_id)
    ai_rec = "MANUAL_REVIEW"
    if investigation:
        reasoning = reason_about_case(investigation)
        ai_rec = reasoning.recommended_next_step

        # Log AI_ASSESSMENT_GENERATED audit event if not already present
        existing_ai_evt = (
            db.query(CaseAuditEvent)
            .filter(
                CaseAuditEvent.transaction_id == transaction_id,
                CaseAuditEvent.event_type == "AI_ASSESSMENT_GENERATED",
            )
            .first()
        )
        if not existing_ai_evt:
            log_audit_event(
                db=db,
                transaction_id=transaction_id,
                event_type="AI_ASSESSMENT_GENERATED",
                actor_type="AI",
                actor_id="RISOLVE_AI_REASONER",
                description=f"AI risk reasoning generated recommendation: {ai_rec}.",
                case_id=case.id,
            )

    # Agreement check
    ai_bucket = _get_decision_bucket(ai_rec)
    human_bucket = _get_decision_bucket(payload.human_decision)
    agreement = (ai_bucket == human_bucket)

    # Require override_reason when overriding AI recommendation
    if not agreement and not payload.override_reason:
        raise ValueError("An override_reason is required when overriding the AI recommendation.")

    expected_override = payload.override_reason if not agreement else None

    # Idempotency check: duplicate click or network retry with identical payload returns existing case cleanly
    if (
        case.status == "REVIEWED"
        and case.human_decision == payload.human_decision
        and case.decision_reason == payload.decision_reason
        and case.override_reason == expected_override
    ):
        return case

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    
    try:
        case.human_decision = payload.human_decision
        case.decision_reason = payload.decision_reason
        case.reviewer_note = payload.reviewer_note
        case.reviewer_id = actual_reviewer
        case.ai_recommendation = ai_rec
        case.ai_human_agreement = agreement
        case.override_reason = expected_override
        case.status = "REVIEWED"
        case.decision_timestamp = now
        case.reviewed_at = now

        # Calculate review duration seconds if investigation start time is available
        start_time = case.investigation_started_at or case.created_at
        if start_time:
            delta = (now - start_time).total_seconds()
            case.review_duration_seconds = max(int(delta), 1)

        db.commit()
        db.refresh(case)

        # Log audit events AFTER SUCCESSFUL COMMIT
        log_audit_event(
            db=db,
            transaction_id=transaction_id,
            event_type="HUMAN_DECISION_RECORDED",
            actor_type="HUMAN",
            actor_id=actual_reviewer,
            description=f"Human decision recorded: {payload.human_decision}. Reason: {payload.decision_reason or 'None'}.",
            case_id=case.id,
        )

        publish_event_sync(
            event_type=EventType.HUMAN_DECISION_RECORDED.value,
            transaction_id=transaction_id,
            case_id=case.id,
            actor_type="HUMAN",
            severity=EventSeverity.INFO.value,
            payload={
                "human_decision": payload.human_decision,
                "decision_reason": payload.decision_reason,
                "ai_recommendation": ai_rec,
                "ai_human_agreement": agreement,
                "reviewer_id": actual_reviewer,
            },
        )

        if not agreement:
            log_audit_event(
                db=db,
                transaction_id=transaction_id,
                event_type="AI_RECOMMENDATION_OVERRIDDEN",
                actor_type="HUMAN",
                actor_id=actual_reviewer,
                description=f"AI recommendation ({ai_rec}) overridden by human decision ({payload.human_decision}). Reason: {payload.override_reason}.",
                case_id=case.id,
            )
            publish_event_sync(
                event_type=EventType.AI_RECOMMENDATION_OVERRIDDEN.value,
                transaction_id=transaction_id,
                case_id=case.id,
                actor_type="HUMAN",
                severity=EventSeverity.WARNING.value,
                payload={
                    "ai_recommendation": ai_rec,
                    "human_decision": payload.human_decision,
                    "override_reason": payload.override_reason,
                },
            )

        publish_event_sync(
            event_type=EventType.CASE_STATUS_CHANGED.value,
            transaction_id=transaction_id,
            case_id=case.id,
            actor_type="SYSTEM",
            severity=EventSeverity.INFO.value,
            payload={
                "previous_status": "REVIEW_READY",
                "new_status": "REVIEWED",
            },
        )

    except Exception as err:
        db.rollback()
        raise err

    return case


def record_final_outcome(
    db: Session, transaction_id: str, final_outcome: str, reviewer_id: Optional[str] = "Demo Reviewer"
) -> RiskCase:
    """Record final outcome for a case."""
    if final_outcome not in [e.value for e in FinalOutcomeEnum]:
        raise ValueError(f"Invalid final_outcome: {final_outcome}")

    case = get_or_create_case(db, transaction_id)
    if case.final_outcome == final_outcome:
        return case

    try:
        case.final_outcome = final_outcome
        db.commit()
        db.refresh(case)

        log_audit_event(
            db=db,
            transaction_id=transaction_id,
            event_type="FINAL_OUTCOME_RECORDED",
            actor_type="HUMAN",
            actor_id=reviewer_id or "Demo Reviewer",
            description=f"Final case outcome recorded: {final_outcome}.",
            case_id=case.id,
        )

        publish_event_sync(
            event_type=EventType.FINAL_OUTCOME_RECORDED.value,
            transaction_id=transaction_id,
            case_id=case.id,
            actor_type="HUMAN",
            severity=EventSeverity.INFO.value,
            payload={
                "final_outcome": final_outcome,
                "reviewer_id": reviewer_id or "Demo Reviewer",
            },
        )
    except Exception as err:
        db.rollback()
        raise err

    return case


def record_feedback(
    db: Session, transaction_id: str, payload: FeedbackRequest, reviewer_id: Optional[str] = "Demo Reviewer"
) -> RiskCase:
    """Record reviewer feedback for structured operational analysis."""
    case = get_or_create_case(db, transaction_id)
    encoded_types = json.dumps(payload.useful_evidence_types)
    if case.ai_recommendation_useful == payload.ai_recommendation_useful and case.useful_evidence_types == encoded_types:
        return case

    try:
        case.useful_evidence_types = encoded_types
        case.ai_recommendation_useful = payload.ai_recommendation_useful
        db.commit()
        db.refresh(case)

        log_audit_event(
            db=db,
            transaction_id=transaction_id,
            event_type="FEEDBACK_SUBMITTED",
            actor_type="HUMAN",
            actor_id=reviewer_id or "Demo Reviewer",
            description=f"Reviewer feedback recorded. AI useful: {payload.ai_recommendation_useful or 'N/A'}.",
            case_id=case.id,
        )

        publish_event_sync(
            event_type=EventType.FEEDBACK_SUBMITTED.value,
            transaction_id=transaction_id,
            case_id=case.id,
            actor_type="HUMAN",
            severity=EventSeverity.INFO.value,
            payload={
                "ai_recommendation_useful": payload.ai_recommendation_useful,
                "useful_evidence_types": payload.useful_evidence_types,
                "reviewer_id": reviewer_id or "Demo Reviewer",
            },
        )
    except Exception as err:
        db.rollback()
        raise err

    return case


def get_case_audit_trail(db: Session, transaction_id: str) -> List[CaseAuditEvent]:
    """Retrieve full append-only audit trail for a transaction."""
    return (
        db.query(CaseAuditEvent)
        .filter(CaseAuditEvent.transaction_id == transaction_id)
        .order_by(CaseAuditEvent.event_timestamp.asc(), CaseAuditEvent.id.asc())
        .all()
    )


def calculate_risk_ops_analytics(db: Session) -> RiskOpsAnalyticsResponse:
    """Calculate operational risk metrics, agreement rates, and false positive/missed risk breakdowns."""
    all_cases = db.query(RiskCase).all()
    total_cases = len(all_cases)
    reviewed_cases_list = [c for c in all_cases if c.status == "REVIEWED"]
    reviewed_count = len(reviewed_cases_list)
    pending_count = total_cases - reviewed_count

    confirmed_risk_count = sum(1 for c in all_cases if c.final_outcome == "CONFIRMED_RISK")
    verified_legitimate_count = sum(1 for c in all_cases if c.final_outcome == "VERIFIED_LEGITIMATE")
    insufficient_evidence_count = sum(1 for c in all_cases if c.final_outcome == "INSUFFICIENT_EVIDENCE")

    # Agreement and Override Rates
    if reviewed_count > 0:
        agreements = sum(1 for c in reviewed_cases_list if c.ai_human_agreement is True)
        overrides = sum(1 for c in reviewed_cases_list if c.ai_human_agreement is False)
        agreement_rate = round((agreements / reviewed_count) * 100, 1)
        override_rate = round((overrides / reviewed_count) * 100, 1)

        durations = [c.review_duration_seconds for c in reviewed_cases_list if c.review_duration_seconds is not None]
        avg_time = round(sum(durations) / len(durations), 1) if durations else None
    else:
        agreement_rate = None
        override_rate = None
        avg_time = None

    # Priority distribution based on Case Intelligence
    priority_dist = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    potential_fp = []
    potential_mr = []

    for c in all_cases:
        intel = build_case_intelligence(db, c.transaction_id)
        if intel:
            level = intel.priority_level
            priority_dist[level] = priority_dist.get(level, 0) + 1
            ml_prob = intel.ml_risk_probability
            p_score = intel.case_priority_score

            # Potential False Positive: ML flagged risk (prob >= 0.4) BUT human final outcome is VERIFIED_LEGITIMATE
            if ml_prob >= 0.4 and c.final_outcome == "VERIFIED_LEGITIMATE":
                potential_fp.append(
                    PotentialCaseDetail(
                        transaction_id=c.transaction_id,
                        ml_risk_probability=ml_prob,
                        case_priority_score=p_score,
                        ai_recommendation=c.ai_recommendation,
                        human_decision=c.human_decision,
                        final_outcome=c.final_outcome,
                        override_reason=c.override_reason,
                        explanation="Human-reviewed legitimate after risk flag",
                    )
                )

            # Potential Missed Risk: ML indicated low risk (prob < 0.4) BUT human final outcome is CONFIRMED_RISK
            if ml_prob < 0.4 and c.final_outcome == "CONFIRMED_RISK":
                potential_mr.append(
                    PotentialCaseDetail(
                        transaction_id=c.transaction_id,
                        ml_risk_probability=ml_prob,
                        case_priority_score=p_score,
                        ai_recommendation=c.ai_recommendation,
                        human_decision=c.human_decision,
                        final_outcome=c.final_outcome,
                        override_reason=c.override_reason,
                        explanation="Human-confirmed risk despite low ML risk",
                    )
                )

    outcome_dist = {
        "PENDING": sum(1 for c in all_cases if c.final_outcome in [None, "PENDING"]),
        "VERIFIED_LEGITIMATE": verified_legitimate_count,
        "CONFIRMED_RISK": confirmed_risk_count,
        "INSUFFICIENT_EVIDENCE": insufficient_evidence_count,
    }

    override_reasons_dist: Dict[str, int] = {}
    for c in reviewed_cases_list:
        if c.ai_human_agreement is False and c.override_reason:
            override_reasons_dist[c.override_reason] = override_reasons_dist.get(c.override_reason, 0) + 1

    return RiskOpsAnalyticsResponse(
        total_cases=total_cases,
        pending_reviews=pending_count,
        reviewed_cases=reviewed_count,
        confirmed_risk_count=confirmed_risk_count,
        verified_legitimate_count=verified_legitimate_count,
        insufficient_evidence_count=insufficient_evidence_count,
        ai_human_agreement_rate=agreement_rate,
        ai_override_rate=override_rate,
        average_review_time_seconds=avg_time,
        priority_distribution=priority_dist,
        outcome_distribution=outcome_dist,
        override_reasons=override_reasons_dist,
        potential_false_positives_count=len(potential_fp),
        potential_false_positives=potential_fp,
        potential_missed_risk_count=len(potential_mr),
        potential_missed_risk=potential_mr,
    )
