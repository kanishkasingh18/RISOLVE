from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.models.user import User, UserRole
from app.auth.security import get_password_hash, verify_password
from app.core.config import settings

DEMO_USERS = [
    {
        "username": "analyst",
        "display_name": "Kanishka Demo",
        "password": "analyst123",
        "role": UserRole.RISK_ANALYST,
    },
    {
        "username": "manager",
        "display_name": "Risk Manager",
        "password": "manager123",
        "role": UserRole.RISK_MANAGER,
    },
    {
        "username": "admin",
        "display_name": "Risk Administrator",
        "password": "admin123",
        "role": UserRole.RISK_ADMIN,
    },
    {
        "username": "viewer",
        "display_name": "Read Only Observer",
        "password": "viewer123",
        "role": UserRole.READ_ONLY,
    },
]

def seed_demo_users(db: Session):
    """Seed demo accounts if auth mode is demo or public_demo and users do not already exist."""
    mode = settings.RISOLVE_AUTH_MODE.lower().strip()
    if mode not in ("demo", "public_demo"):
        return

    for user_def in DEMO_USERS:
        if mode == "public_demo" and user_def["role"] == UserRole.RISK_ADMIN:
            continue
        existing = db.query(User).filter(User.username == user_def["username"]).first()
        if not existing:
            user = User(
                username=user_def["username"],
                display_name=user_def["display_name"],
                password_hash=get_password_hash(user_def["password"]),
                role=user_def["role"],
                is_active=True,
                created_at=datetime.now(timezone.utc),
            )
            db.add(user)
    db.commit()

def get_user_by_username(db: Session, username: str) -> User | None:
    user = db.query(User).filter(User.username == username, User.is_active == True).first()
    if user and settings.RISOLVE_AUTH_MODE.lower().strip() == "public_demo" and user.role == UserRole.RISK_ADMIN:
        return None
    return user

def authenticate_user(db: Session, username: str, password: str) -> User | None:
    user = get_user_by_username(db, username)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    
    # Update last login timestamp
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return user
