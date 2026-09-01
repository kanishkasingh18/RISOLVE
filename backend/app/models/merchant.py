from sqlalchemy import Column, Integer, String, Float
from app.database.session import Base

class Merchant(Base):
    __tablename__ = "merchants"

    id = Column(Integer, primary_key=True, index=True)
    merchant_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    country = Column(String, nullable=False)
    business_size = Column(String, nullable=False)
    age_days = Column(Integer, nullable=False)
    
    # Final state trackers for analytics, NOT ML features for transactions
    total_transactions = Column(Integer, default=0)
    average_transaction_amount = Column(Float, default=0.0)
