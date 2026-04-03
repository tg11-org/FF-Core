"""
Internal API schemas for Pulse worker communication.

These are NOT user-facing - only Pulse and internal services use these.
"""
from uuid import UUID
from datetime import datetime
from typing import Optional, Any, Dict

from pydantic import BaseModel, Field

from app.schemas.common import BaseSchema


class JobUpdateRequest(BaseSchema):
    """Request to update job status."""

    status: str = Field(..., description="Job status")
    error_text: Optional[str] = Field(None, description="Error message if failed")
    started_at: Optional[datetime] = Field(None, description="Start timestamp")
    finished_at: Optional[datetime] = Field(None, description="End timestamp")


class InstanceUpdateRequest(BaseSchema):
    """Request to update instance status."""

    status: str = Field(..., description="Instance status")
    provider_ref: Optional[str] = Field(None, description="Provider reference (VMID/CTID)")
    primary_ip: Optional[str] = Field(None, description="Primary IP address")


class JobDetailResponse(BaseSchema):
    """Full job details for internal consumption."""

    id: UUID = Field(..., description="Job ID")
    instance_id: UUID = Field(..., description="Instance ID")
    type: str = Field(..., description="Job type")
    status: str = Field(..., description="Job status")
    payload_json: Optional[Dict[str, Any]] = Field(None, description="Job payload")
    error_text: Optional[str] = Field(None, description="Error message")
    created_at: datetime = Field(..., description="Created timestamp")
    started_at: Optional[datetime] = Field(None, description="Started timestamp")
    finished_at: Optional[datetime] = Field(None, description="Finished timestamp")


class InstanceDetailResponse(BaseSchema):
    """Full instance details for internal consumption."""

    id: UUID = Field(..., description="Instance ID")
    account_id: UUID = Field(..., description="Account ID")
    plan_id: UUID = Field(..., description="Plan ID")
    node_id: Optional[UUID] = Field(None, description="Node ID")
    provider_ref: Optional[str] = Field(None, description="Provider reference")
    kind: str = Field(..., description="Instance kind")
    hostname: str = Field(..., description="Hostname")
    status: str = Field(..., description="Instance status")
    primary_ip: Optional[str] = Field(None, description="Primary IP")
    vcpu: int = Field(..., description="vCPU count")
    ram_mb: int = Field(..., description="RAM in MB")
    disk_gb: int = Field(..., description="Disk in GB")
    created_at: datetime = Field(..., description="Created timestamp")
    updated_at: datetime = Field(..., description="Updated timestamp")
