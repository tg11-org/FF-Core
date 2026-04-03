"""
Common Pydantic schemas used across the API.
"""
from typing import Any, Dict, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class StatusResponse(BaseModel):
    """Health / status response."""

    status: str = Field(..., description="Service status")
    service: str = Field(..., description="Service name")


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Additional error details")
    code: Optional[str] = Field(None, description="Error code")


class BaseSchema(BaseModel):
    """Base schema with common fields."""

    class Config:
        from_attributes = True
        populate_by_name = True


class PaginatedResponse(BaseSchema):
    """Standard paginated response."""

    items: list[Any] = Field(..., description="Response items")
    total: int = Field(..., description="Total count")
    offset: int = Field(..., description="Offset")
    limit: int = Field(..., description="Limit")
