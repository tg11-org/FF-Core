"""
SQLAlchemy ORM models for Core domain entities.
"""
from datetime import datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, JSON, Boolean, Text
from sqlalchemy.dialects.postgresql import UUID

from app.db.base import Base


class UserRole(str, Enum):
    """User roles and permissions."""

    ADMIN = "admin"
    CUSTOMER = "customer"
    SUPPORT = "support"


class AccountStatus(str, Enum):
    """Account lifecycle statuses."""

    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"


class BillingStatus(str, Enum):
    """Billing/payment statuses."""

    ACTIVE = "active"
    PAST_DUE = "past_due"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"


class Account(Base):
    """
    Customer account / organization.

    Groups users, instances, and billing under one entity.
    """

    __tablename__ = "accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False)
    status = Column(String(50), default=AccountStatus.ACTIVE, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Account({self.name}: {self.status})>"


class User(Base):
    """
    Platform user account.

    Belongs to an account and has a role (admin, customer, support).
    """

    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), default=UserRole.CUSTOMER, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<User({self.email}: {self.role})>"


class BillingSubscription(Base):
    """
    Account billing subscription.

    Tracks active subscription, renewal date, and payment status.
    """

    __tablename__ = "billing_subscriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False, unique=True)
    status = Column(String(50), default=BillingStatus.ACTIVE, nullable=False)
    current_period_start = Column(DateTime, nullable=True)
    current_period_end = Column(DateTime, nullable=True)
    renewal_date = Column(DateTime, nullable=True)
    price_monthly_cents = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<BillingSubscription({self.account_id}: {self.status})>"


class BillingInvoice(Base):
    """
    Monthly invoice for account.

    Records charges, due date, and payment status.
    """

    __tablename__ = "billing_invoices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False, index=True)
    subscription_id = Column(
        UUID(as_uuid=True), ForeignKey("billing_subscriptions.id"), nullable=False
    )
    invoice_number = Column(String(50), unique=True, nullable=False)
    amount_cents = Column(Integer, nullable=False)
    due_date = Column(DateTime, nullable=False)
    paid_date = Column(DateTime, nullable=True)
    status = Column(String(50), default="unpaid", nullable=False)  # unpaid / paid / failed
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<BillingInvoice({self.invoice_number}: {self.status})>"


class InstanceKind(str, Enum):
    """Types of instances."""

    VM = "vm"
    CONTAINER = "ct"
    VPN = "vpn"
    STORAGE = "storage"


class InstanceStatus(str, Enum):
    """Instance lifecycle statuses."""

    PROVISIONING = "provisioning"
    RUNNING = "running"
    STOPPED = "stopped"
    SUSPENDED = "suspended"
    DELETING = "deleting"
    DELETED = "deleted"
    FAILED = "failed"


class NodeRole(str, Enum):
    """Node resource specialization."""

    GENERAL = "general"
    HIGHRAM = "highram"
    HIGHCPU = "highcpu"
    STORAGE = "storage"


class JobType(str, Enum):
    """Job operation types."""

    PROVISION_INSTANCE = "provision_instance"
    START_INSTANCE = "start_instance"
    STOP_INSTANCE = "stop_instance"
    REBOOT_INSTANCE = "reboot_instance"
    DELETE_INSTANCE = "delete_instance"
    RESIZE_INSTANCE = "resize_instance"
    SYNC_STATE = "sync_state"
    BACKUP_INSTANCE = "backup_instance"


class JobStatus(str, Enum):
    """Job execution statuses."""

    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    RETRYING = "retrying"


class Plan(Base):
    """
    Compute plan definition.

    Represents a configurable instance tier with CPU, memory, disk, and pricing.
    """

    __tablename__ = "plans"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    family = Column(String(50), nullable=False)  # balanced / hr / hc / vpn / storage
    instance_type = Column(String(50), nullable=False)  # vm / ct / service
    vcpu = Column(Integer, nullable=False)
    ram_mb = Column(Integer, nullable=False)
    disk_gb = Column(Integer, nullable=False)
    bandwidth_tb = Column(Float, nullable=False, default=0.0)
    price_monthly = Column(Float, nullable=False)
    active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Plan({self.code}: {self.vcpu}vCPU/{self.ram_mb}MB)>"


class Node(Base):
    """
    Hypervisor compute node.

    Represents a Proxmox node where instances run.
    """

    __tablename__ = "nodes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), unique=True, nullable=False, index=True)
    provider = Column(String(50), default="proxmox", nullable=False)
    role = Column(String(50), default="general", nullable=False)
    status = Column(String(50), default="online", nullable=False)
    total_vcpu = Column(Integer, nullable=False)
    total_ram_mb = Column(Integer, nullable=False)
    total_disk_gb = Column(Integer, nullable=False)
    reserved_vcpu = Column(Integer, default=0, nullable=False)
    reserved_ram_mb = Column(Integer, default=0, nullable=False)
    reserved_disk_gb = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Node({self.name}: {self.status})>"


class Instance(Base):
    """
    Customer compute instance.

    Represents a running or provisioned VM, container, or service owned by an account.
    """

    __tablename__ = "instances"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    account_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id"), nullable=False)
    node_id = Column(UUID(as_uuid=True), ForeignKey("nodes.id"), nullable=True)
    provider_ref = Column(String(255), nullable=True)  # VMID, CTID, or service ID
    kind = Column(String(50), default=InstanceKind.VM, nullable=False)
    hostname = Column(String(255), nullable=False)
    status = Column(String(50), default=InstanceStatus.PROVISIONING, nullable=False)
    primary_ip = Column(String(45), nullable=True)
    vcpu = Column(Integer, nullable=False)
    ram_mb = Column(Integer, nullable=False)
    disk_gb = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Instance({self.hostname}: {self.status})>"


class Job(Base):
    """
    Asynchronous task for instance operations.

    Queued and executed by Pulse worker. Tracks provision, lifecycle, and sync jobs.
    """

    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    instance_id = Column(UUID(as_uuid=True), ForeignKey("instances.id"), nullable=False, index=True)
    type = Column(String(50), nullable=False)
    status = Column(String(50), default=JobStatus.QUEUED, nullable=False)
    payload_json = Column(JSON, nullable=True)
    error_text = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)

    def __repr__(self) -> str:
        return f"<Job({self.type}: {self.status})>"


class AuditEvent(Base):
    """
    Audit log entry for compliance and troubleshooting.

    Records user actions on instances and accounts.
    """

    __tablename__ = "audit_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    instance_id = Column(UUID(as_uuid=True), ForeignKey("instances.id"), nullable=True)
    action = Column(String(255), nullable=False)  # instance_created, instance_deleted, etc
    resource_type = Column(String(50), nullable=False)  # instance, account, user, etc
    resource_id = Column(String(255), nullable=True)
    details_json = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    def __repr__(self) -> str:
        return f"<AuditEvent({self.action}: {self.resource_type})>"
