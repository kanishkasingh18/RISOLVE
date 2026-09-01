from fastapi import Depends, HTTPException, status, Query, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.user import User, UserRole
from app.auth.security import decode_access_token
from app.auth.service import get_user_by_username

security_scheme = HTTPBearer(auto_error=False)

ROLE_HIERARCHY = {
    UserRole.READ_ONLY: 1,
    UserRole.RISK_ANALYST: 2,
    UserRole.RISK_MANAGER: 3,
    UserRole.RISK_ADMIN: 4,
}

async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    token_query: str | None = Query(None, alias="token"),
    db: Session = Depends(get_db)
) -> User:
    """
    Extract and validate JWT token from Bearer header or token query parameter (used for EventSource SSE).
    """
    token = None
    if credentials and credentials.credentials:
        token = credentials.credentials
    elif token_query:
        token = token_query

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "UNAUTHORIZED", "message": "Authentication required. Token missing."},
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "UNAUTHORIZED", "message": "Invalid or expired access token."},
            headers={"WWW-Authenticate": "Bearer"},
        )

    username = payload.get("sub")
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "UNAUTHORIZED", "message": "Token payload invalid."},
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = get_user_by_username(db, username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "UNAUTHORIZED", "message": "User not found or inactive."},
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def require_role(min_role: str):
    """
    FastAPI dependency factory enforcing server-side Role-Based Access Control.
    Allows users with role rank >= min_role rank.
    """
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        user_rank = ROLE_HIERARCHY.get(current_user.role, 0)
        required_rank = ROLE_HIERARCHY.get(min_role, 99)

        if user_rank < required_rank:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": "FORBIDDEN",
                    "message": f"Operation requires role '{min_role}' or higher. Your role: '{current_user.role}'."
                }
            )
        return current_user

    return role_checker
