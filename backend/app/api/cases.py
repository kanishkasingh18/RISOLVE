from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.schemas.cases import RiskCaseResponse, ReviewNoteRequest
from app.services.cases import get_or_create_case, update_case_status, mark_case_reviewed
from app.auth.dependencies import get_current_user, require_role
from app.models.user import User, UserRole

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/{transaction_id}", response_model=RiskCaseResponse)
def get_case(
    transaction_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    case = get_or_create_case(db, transaction_id)
    return case

@router.post("/{transaction_id}/investigate", response_model=RiskCaseResponse)
def start_investigation(
    transaction_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_ANALYST))
):
    try:
        case = update_case_status(db, transaction_id, "REVIEW_READY")
        return case
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))

@router.post("/{transaction_id}/review", response_model=RiskCaseResponse)
def review_case(
    transaction_id: str,
    payload: ReviewNoteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.RISK_ANALYST))
):
    try:
        case = mark_case_reviewed(db, transaction_id, payload.note)
        return case
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))
