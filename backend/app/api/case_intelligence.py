from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.schemas.case_intelligence import CaseIntelligenceResponse
from app.services.case_intelligence import build_case_intelligence

from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/{transaction_id}", response_model=CaseIntelligenceResponse)
def get_case_intelligence(
    transaction_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = build_case_intelligence(db, transaction_id)
    if not result:
        raise HTTPException(status_code=404, detail="Transaction not found or unable to build case intelligence")
    return result
