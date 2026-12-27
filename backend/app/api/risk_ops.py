from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database.session import SessionLocal
from app.schemas.cases import RiskCaseResponse
from app.schemas.risk_ops import (
    HumanDecisionRequest,
    FinalOutcomeRequest,
    FeedbackRequest,
    AuditEventResponse,
    RiskOpsAnalyticsResponse,
)
from app.services.risk_ops import (
    record_human_decision,
    record_final_outcome,
    record_feedback,
    get_case_audit_trail,
    calculate_risk_ops_analytics,
)
from app.auth.dependencies import get_current_user, require_role
from app.models.user import User, UserRole
from app.core.logging import logger

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/cases/{transaction_id}/decision", response_model=RiskCaseResponse)
def post_human_decision(
    transaction_id: str,
    payload: HumanDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_ANALYST))
):
    try:
        # Reviewer identity derived authoritatively from authenticated session
        case = record_human_decision(db, transaction_id, payload, reviewer_id=current_user.username)
        return case
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))
    except Exception as err:
        logger.error(f"Failed to record human decision for {transaction_id}: {err}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to record human decision."
        )


@router.post("/cases/{transaction_id}/outcome", response_model=RiskCaseResponse)
def post_final_outcome(
    transaction_id: str,
    payload: FinalOutcomeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_ANALYST))
):
    try:
        case = record_final_outcome(db, transaction_id, payload.final_outcome, reviewer_id=current_user.username)
        return case
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))
    except Exception as err:
        logger.error(f"Failed to record final outcome for {transaction_id}: {err}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to record final outcome."
        )


@router.post("/cases/{transaction_id}/feedback", response_model=RiskCaseResponse)
def post_reviewer_feedback(
    transaction_id: str,
    payload: FeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_ANALYST))
):
    try:
        case = record_feedback(db, transaction_id, payload, reviewer_id=current_user.username)
        return case
    except Exception as err:
        logger.error(f"Failed to record reviewer feedback for {transaction_id}: {err}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to record reviewer feedback."
        )


@router.get("/cases/{transaction_id}/audit", response_model=List[AuditEventResponse])
def get_audit_trail(
    transaction_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    events = get_case_audit_trail(db, transaction_id)
    return events


@router.get("/risk-operations/analytics", response_model=RiskOpsAnalyticsResponse)
def get_risk_operations_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_MANAGER))
):
    analytics = calculate_risk_ops_analytics(db)
    return analytics
