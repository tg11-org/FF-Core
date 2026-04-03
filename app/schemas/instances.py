"""
Instance-related Pydantic schemas for request/response validation.
"""
from uuid import UUID
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import BaseSchema


class InstanceCreateRequest(BaseSchema):
    """Request to create a new instance."""

    plan_id: UUID = Field(..., description="Plan ID")
    hostname: str = Field(..., min_length=1, max_length=255, description="Instance hostname")


class InstanceResponse(BaseSchema):
    """Instance resource response."""

    id: UUID = Field(..., description="Instance ID")
    account_id: UUID = Field(..., description="Account ID")
    plan_id: UUID = Field(..., description="Plan ID")
    node_id: Optional[UUID] = Field(None, description="Assigned node ID")
    provider_ref: Optional[str] = Field(None, description="Provider reference (VMID/CTID)")
    kind: str = Field(..., description="Instance kind (vm/ct/vpn/storage)")
    hostname: str = Field(..., description="Instance hostname")
    status: str = Field(..., description="Instance status")
    primary_ip: Optional[str] = Field(None, description="Primary IP address")
    vcpu: int = Field(..., description="CPU cores")
    ram_mb: int = Field(..., description="Memory in MB")
    disk_gb: int = Field(..., description="Disk in GB")
    created_at: datetime = Field(..., description="Created timestamp")
    updated_at: datetime = Field(..., description="Updated timestamp")


class JobResponse(BaseSchema):
    """Job resource response."""

    id: UUID = Field(..., description="Job ID")
    instance_id: UUID = Field(..., description="Associated instance ID")
    type: str = Field(..., description="Job type")
    status: str = Field(..., description="Job status")
    created_at: datetime = Field(..., description="Created timestamp")
    started_at: Optional[datetime] = Field(None, description="Start timestamp")
    finished_at: Optional[datetime] = Field(None, description="Finish timestamp")


class InstanceCreateResponse(BaseSchema):
    """Response after creating an instance."""

    instance: InstanceResponse = Field(..., description="Created instance")
    job: JobResponse = Field(..., description="Created job")
