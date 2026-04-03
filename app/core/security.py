"""
Security utilities for authentication.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
import secrets

from passlib.context import CryptContext
import jwt

from app.core.config import settings


# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        Hashed password
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.

    Args:
        plain_password: Plain text password
        hashed_password: Hashed password

    Returns:
        True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


# JWT token generation (stub - implement proper JWT later)
SECRET_KEY: str = settings.SECRET_KEY or "dev-secret-key-change-me"
ALGORITHM: str = "HS256"
TOKEN_EXPIRE_HOURS: int = 24


def create_access_token(user_id: str, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.

    Args:
        user_id: User ID to encode in token
        expires_delta: Optional custom expiration time

    Returns:
        JWT token string
    """
    if expires_delta is None:
        expires_delta = timedelta(hours=TOKEN_EXPIRE_HOURS)

    expire = datetime.now(timezone.utc) + expires_delta
    payload = {
        "sub": user_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token


def verify_token(token: str) -> Optional[str]:
    """
    Verify and decode JWT token.

    Args:
        token: JWT token string

    Returns:
        User ID if valid, None if invalid
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            return None
        return user_id
    except jwt.InvalidTokenError:
        return None


def get_current_user_id(token: str) -> Optional[str]:
    """
    Extract current user ID from token (for FastAPI Depends).

    Args:
        token: Bearer token from Authorization header

    Returns:
        User ID or None if invalid
    """
    if not token:
        return None
    # Remove "Bearer " prefix if present
    if token.startswith("Bearer "):
        token = token[7:]
    return verify_token(token)
