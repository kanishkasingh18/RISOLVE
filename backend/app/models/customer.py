from sqlalchemy import Column, Integer, String, Float, DateTime
from app.database.session import Base

class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(String, unique=True, index=True, nullable=False)
    age_days = Column(Integer, nullable=False)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    country = Column(String, nullable=False)
    account_created_at = Column(DateTime, nullable=False)
    
    # Final state trackers
    total_transactions = Column(Integer, default=0)
    successful_transactions = Column(Integer, default=0)
    failed_transactions = Column(Integer, default=0)
    refund_count = Column(Integer, default=0)
    dispute_count = Column(Integer, default=0)
    average_transaction_amount = Column(Float, default=0.0)
    device_count = Column(Integer, default=1)
    known_device_count = Column(Integer, default=1)
