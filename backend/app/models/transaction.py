from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from app.database.session import Base
import json

class Transaction(Base):
    __tablename__ = "transactions"

    # Identifiers
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, unique=True, index=True, nullable=False)
    merchant_id = Column(String, ForeignKey("merchants.merchant_id"), index=True, nullable=False)
    customer_id = Column(String, ForeignKey("customers.customer_id"), index=True, nullable=False)
    timestamp = Column(DateTime, index=True, nullable=False)

    # Core
    amount = Column(Float, nullable=False)
    currency = Column(String, default="INR")
    payment_method = Column(String, nullable=False)
    payment_status = Column(String, nullable=False)
    
    # Context
    device_id = Column(String, nullable=False)
    device_age_days = Column(Integer, nullable=False)
    is_new_device = Column(Boolean, nullable=False)
    is_new_payment_instrument = Column(Boolean, nullable=False)
    ip_country = Column(String, nullable=False)
    customer_country = Column(String, nullable=False)
    merchant_country = Column(String, nullable=False)
    location_distance_km = Column(Float, nullable=False)
    
    # Temporal/Historical Features (Calculated STRICTLY PRE-TRANSACTION)
    transaction_velocity_10m = Column(Integer, nullable=False)
    transaction_velocity_1h = Column(Integer, nullable=False)
    customer_transaction_count = Column(Integer, nullable=False)
    customer_success_count = Column(Integer, nullable=False)
    customer_failed_count = Column(Integer, nullable=False)
    customer_dispute_count = Column(Integer, nullable=False)
    customer_average_amount = Column(Float, nullable=False)
    merchant_average_amount = Column(Float, nullable=False)
    amount_deviation_ratio = Column(Float, nullable=False)
    
    customer_tenure_days = Column(Integer, nullable=False)
    previous_success_rate = Column(Float, nullable=False)
    previous_transaction_count = Column(Integer, nullable=False)
    previous_dispute_count = Column(Integer, nullable=False)
    
    merchant_customer_relationship_days = Column(Integer, nullable=False)
    historical_behavior_consistency = Column(Float, nullable=False)
    
    known_device = Column(Boolean, nullable=False)
    known_payment_instrument = Column(Boolean, nullable=False)
    
    merchant_historical_risk_rate = Column(Float, nullable=False)
    historical_risk_rate = Column(Float, nullable=False) # Customer
    
    refund_history = Column(Integer, nullable=False)
    chargeback_history = Column(Integer, nullable=False)
    
    # Derived Risk Signals
    amount_anomaly_score = Column(Float, nullable=False)
    velocity_anomaly_score = Column(Float, nullable=False)
    device_risk_indicator = Column(Float, nullable=False)
    location_anomaly_score = Column(Float, nullable=False)
    payment_instrument_risk = Column(Float, nullable=False)
    behavior_change_score = Column(Float, nullable=False)
    
    # Transaction Outcomes (NOT ML FEATURES)
    was_refunded = Column(Boolean, default=False)
    was_chargebacked = Column(Boolean, default=False)
    
    # Metadata & Targets
    hour_of_day = Column(Integer, nullable=False)
    is_unusual_hour = Column(Boolean, nullable=False)
    risk_label = Column(Integer, nullable=False) # 0 or 1
    scenario_type = Column(String, nullable=False)
    risk_reason_codes = Column(String, nullable=False) # Stored as JSON string
    
    @property
    def parsed_risk_reason_codes(self):
        try:
            return json.loads(self.risk_reason_codes)
        except:
            return []
