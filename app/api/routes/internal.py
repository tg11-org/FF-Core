"""
Internal service-to-service routes for worker integrations.

These endpoints are intended for trusted backend services like Pulse.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.models import Instance, Job, JobStatus
from app.db.session import get_db
from app.schemas.instances import InstanceResponse, JobResponse

router = APIRouter(prefix="/internal", tags=["internal"])


def _set_model_attr(model: Any, attr_name: str, value: Any) -> None:
    """Set SQLAlchemy model attributes with dynamic typing-friendly access."""
    setattr(model, attr_name, value)


class InternalJobUpdateRequest(BaseModel):
    """Patch payload for internal job updates."""

    status: str = Field(..., description="Job status")
    error_text: Optional[str] = Field(None, description="Optional job error details")


class InternalInstanceUpdateRequest(BaseModel):
    """Patch payload for internal instance updates."""

    status: Optional[str] = Field(None, description="Instance status")
    provider_ref: Optional[str] = Field(None, description="Provider reference")
    primary_ip: Optional[str] = Field(None, description="Primary IP")


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job_internal(job_id: UUID, db: Session = Depends(get_db)) -> JobResponse:
    """Fetch one job by ID for internal workers."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return JobResponse.from_orm(job)  # type: ignore


@router.patch("/jobs/{job_id}", response_model=JobResponse)
def patch_job_internal(
    job_id: UUID,
    request: InternalJobUpdateRequest,
    db: Session = Depends(get_db),
) -> JobResponse:
    """Update job state from worker execution."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    allowed_statuses = {status_item.value for status_item in JobStatus}
    if request.status not in allowed_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid job status '{request.status}'",
        )

    _set_model_attr(job, "status", request.status)
    if request.error_text is not None:
        _set_model_attr(job, "error_text", request.error_text)

    job_started_at = getattr(job, "started_at", None)
    if request.status == JobStatus.RUNNING and not job_started_at:
        _set_model_attr(job, "started_at", datetime.utcnow())

    if request.status in {JobStatus.SUCCEEDED, JobStatus.FAILED}:
        _set_model_attr(job, "finished_at", datetime.utcnow())

    db.add(job)
    db.commit()
    db.refresh(job)
    return JobResponse.from_orm(job)  # type: ignore


@router.get("/instances/{instance_id}", response_model=InstanceResponse)
def get_instance_internal(instance_id: UUID, db: Session = Depends(get_db)) -> InstanceResponse:
    """Fetch one instance by ID for internal workers."""
    instance = db.query(Instance).filter(Instance.id == instance_id).first()
    if not instance:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Instance not found")
    return InstanceResponse.from_orm(instance)  # type: ignore


@router.patch("/instances/{instance_id}", response_model=InstanceResponse)
def patch_instance_internal(
    instance_id: UUID,
    request: InternalInstanceUpdateRequest,
    db: Session = Depends(get_db),
) -> InstanceResponse:
    """Update worker-controlled fields on an instance."""
    instance = db.query(Instance).filter(Instance.id == instance_id).first()
    if not instance:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Instance not found")

    if request.status is not None:
        _set_model_attr(instance, "status", request.status)
    if request.provider_ref is not None:
        _set_model_attr(instance, "provider_ref", request.provider_ref)
    if request.primary_ip is not None:
        _set_model_attr(instance, "primary_ip", request.primary_ip)

    _set_model_attr(instance, "updated_at", datetime.utcnow())

    db.add(instance)
    db.commit()
    db.refresh(instance)
    return InstanceResponse.from_orm(instance)  # type: ignore
