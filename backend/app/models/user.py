from sqlalchemy import Column, Integer, String, Boolean, DateTime
from datetime import datetime, timezone
from app.database.session import Base

class UserRole:
    READ_ONLY = "READ_ONLY"
    RISK_ANALYST = "RISK_ANALYST"
    RISK_MANAGER = "RISK_MANAGER"
    RISK_ADMIN = "RISK_ADMIN"
    
    ALL = [READ_ONLY, RISK_ANALYST, RISK_MANAGER, RISK_ADMIN]

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    display_name = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False, default=UserRole.RISK_ANALYST)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    last_login_at = Column(DateTime, nullable=True)
