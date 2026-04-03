"""
User authentication Pydantic schemas.
"""
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field, EmailStr

from app.schemas.common import BaseSchema


class UserRegisterRequest(BaseSchema):
    """User registration request."""

    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., min_length=8, description="Password (min 8 chars)")
    account_name: str = Field(..., min_length=1, max_length=255, description="Account name")


class UserLoginRequest(BaseSchema):
    """User login request."""

    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., description="Password")


class UserResponse(BaseSchema):
    """User resource response."""

    id: UUID = Field(..., description="User ID")
    account_id: UUID = Field(..., description="Account ID")
    email: str = Field(..., description="User email")
    role: str = Field(..., description="User role")
    is_active: bool = Field(..., description="Active status")
    created_at: datetime = Field(..., description="Created timestamp")
    updated_at: datetime = Field(..., description="Updated timestamp")


class AccountResponse(BaseSchema):
    """Account resource response."""

    id: UUID = Field(..., description="Account ID")
    name: str = Field(..., description="Account name")
    status: str = Field(..., description="Account status")
    created_at: datetime = Field(..., description="Created timestamp")
    updated_at: datetime = Field(..., description="Updated timestamp")


class UserRegisterResponse(BaseSchema):
    """Response after user registration."""

    user: UserResponse = Field(..., description="Created user")
    account: AccountResponse = Field(..., description="Associated account")


class SessionResponse(BaseSchema):
    """Session/auth response after login."""

    user: UserResponse = Field(..., description="User info")
    token: str = Field(..., description="Session token (JWT)")
