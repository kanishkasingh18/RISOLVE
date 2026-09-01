from sqlalchemy.orm import Session
from app.models.transaction import Transaction
from typing import List, Optional

def get_transaction_by_id(db: Session, transaction_id: str) -> Optional[Transaction]:
    return db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()

def get_transactions(db: Session, skip: int = 0, limit: int = 100) -> List[Transaction]:
    return db.query(Transaction).offset(skip).limit(limit).all()

def get_customer_transactions(db: Session, customer_id: str, skip: int = 0, limit: int = 100) -> List[Transaction]:
    return db.query(Transaction).filter(Transaction.customer_id == customer_id).order_by(Transaction.timestamp.desc()).offset(skip).limit(limit).all()

def get_merchant_transactions(db: Session, merchant_id: str, skip: int = 0, limit: int = 100) -> List[Transaction]:
    return db.query(Transaction).filter(Transaction.merchant_id == merchant_id).order_by(Transaction.timestamp.desc()).offset(skip).limit(limit).all()
