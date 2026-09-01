from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.schemas.investigation import InvestigationCase
from app.services.investigation import build_investigation_case

from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/{transaction_id}", response_model=InvestigationCase)
def get_investigation(
    transaction_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    case = build_investigation_case(db, transaction_id)
    if not case:
        raise HTTPException(status_code=404, detail="Transaction not found or related entities missing")
    return case
