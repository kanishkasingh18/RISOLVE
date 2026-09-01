from sqlalchemy.orm import Session
from app.models.merchant import Merchant
from typing import List, Optional

def get_merchant_by_id(db: Session, merchant_id: str) -> Optional[Merchant]:
    return db.query(Merchant).filter(Merchant.merchant_id == merchant_id).first()

def get_merchants(db: Session, skip: int = 0, limit: int = 100) -> List[Merchant]:
    return db.query(Merchant).offset(skip).limit(limit).all()
