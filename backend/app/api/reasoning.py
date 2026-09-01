from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.schemas.reasoning import RiskReasoningResult
from app.services.risk_reasoning import build_and_reason

from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/{transaction_id}", response_model=RiskReasoningResult)
def get_reasoning(
    transaction_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = build_and_reason(db, transaction_id)
    if not result:
        raise HTTPException(status_code=404, detail="Transaction not found or unable to build investigation case")
    return result
