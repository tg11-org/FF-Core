"""
Authentication and user routes.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.auth import (
    UserRegisterRequest,
    UserRegisterResponse,
    UserLoginRequest,
    SessionResponse,
)
from app.services.auth import (
    auth_service,
    UserAlreadyExistsError,
    InvalidCredentialsError,
    UserNotFoundError,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRegisterResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    request: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> UserRegisterResponse:
    """
    Register a new user and create account.

    Args:
        request: Registration request with email, password, account_name
        db: Database session (injected)

    Returns:
        Created user and account

    Raises:
        HTTPException: If registration fails (user exists, validation error)
    """
    try:
        user, account = auth_service.register_user(
            db=db,
            email=request.email,
            password=request.password,
            account_name=request.account_name,
        )

        return UserRegisterResponse(
            user=user,  # type: ignore
            account=account,  # type: ignore
        )

    except UserAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register user",
        )


@router.post("/login", response_model=SessionResponse)
def login_user(
    request: UserLoginRequest,
    db: Session = Depends(get_db),
) -> SessionResponse:
    """
    Authenticate user and return access token.

    Args:
        request: Login request with email and password
        db: Database session (injected)

    Returns:
        User info and access token

    Raises:
        HTTPException: If authentication fails
    """
    try:
        user, token = auth_service.login_user(
            db=db,
            email=request.email,
            password=request.password,
        )

        return SessionResponse(
            user=user,  # type: ignore
            token=token,
        )

    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication failed",
        )
