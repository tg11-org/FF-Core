"""
Health check and status routes.
"""
from fastapi import APIRouter

from app.schemas.common import StatusResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=StatusResponse)
def get_health() -> StatusResponse:
    """
    Health check endpoint.

    Returns:
        Service status and name.
    """
    return StatusResponse(status="ok", service="core")
