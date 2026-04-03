"""
FastAPI dependency injections for authentication and database.
"""
from uuid import UUID
from typing import Optional

from fastapi import Depends, HTTPException, status, Header
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import get_current_user_id
from app.db.models import User
from app.services.auth import auth_service, UserNotFoundError


async def get_auth_token(authorization: Optional[str] = Header(None)) -> str:
    """
    Extract and validate authorization token from header.

    Args:
        authorization: Authorization header value

    Returns:
        Token string

    Raises:
        HTTPException: If token is missing or invalid
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
        )

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format",
        )

    return parts[1]


async def get_current_user(
    token: str = Depends(get_auth_token),
    db: Session = Depends(get_db),
) -> User:
    """
    Get authenticated user from token.

    Use in route handlers: def route(current_user: User = Depends(get_current_user))

    Args:
        token: Auth token (injected)
        db: Database session (injected)

    Returns:
        Authenticated User object

    Raises:
        HTTPException: If token invalid or user not found
    """
    user_id_str = get_current_user_id(token)
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    try:
        user_id = UUID(user_id_str)
        user = auth_service.get_user_by_id(db, user_id)
        return user
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID in token",
        )


async def get_optional_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """
    Get authenticated user if token provided, otherwise None.

    Use in route handlers: def route(user: Optional[User] = Depends(get_optional_user))

    Args:
        authorization: Authorization header (optional)
        db: Database session (injected)

    Returns:
        User object if authenticated, None otherwise
    """
    if not authorization:
        return None

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None

    token = parts[1]
    user_id_str = get_current_user_id(token)
    if not user_id_str:
        return None

    try:
        user_id = UUID(user_id_str)
        user = auth_service.get_user_by_id(db, user_id)
        return user
    except (UserNotFoundError, ValueError):
        return None
