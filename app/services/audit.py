"""
Audit logging service for compliance and troubleshooting.
"""
from uuid import UUID
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.db.models import AuditEvent


class AuditService:
    """
    Service for recording audit events.
    """

    @staticmethod
    def log_event(
        db: Session,
        account_id: UUID,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        user_id: Optional[UUID] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditEvent:
        """
        Log an audit event.

        Args:
            db: Database session
            account_id: Account performing action
            action: Action performed (instance_created, instance_deleted, etc)
            resource_type: Type of resource (instance, account, user, etc)
            resource_id: ID of resource affected
            user_id: User performing action (optional)
            details: Additional details (dict converted to JSON)
            ip_address: Client IP address
            user_agent: Client user agent

        Returns:
            Created AuditEvent
        """
        event = AuditEvent(
            account_id=account_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details_json=details,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.add(event)
        db.commit()
        return event

    @staticmethod
    def log_instance_created(
        db: Session,
        account_id: UUID,
        instance_id: UUID,
        user_id: Optional[UUID] = None,
        hostname: Optional[str] = None,
        plan_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditEvent:
        """
        Log instance creation event.

        Args:
            db: Database session
            account_id: Account ID
            instance_id: Instance ID
            user_id: User ID
            hostname: Instance hostname
            plan_id: Plan ID
            ip_address: Client IP
            user_agent: Client user agent

        Returns:
            Created AuditEvent
        """
        return AuditService.log_event(
            db=db,
            account_id=account_id,
            action="instance_created",
            resource_type="instance",
            resource_id=str(instance_id),
            user_id=user_id,
            details={
                "hostname": hostname,
                "plan_id": plan_id,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_instance_deleted(
        db: Session,
        account_id: UUID,
        instance_id: UUID,
        user_id: Optional[UUID] = None,
        hostname: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditEvent:
        """
        Log instance deletion event.

        Args:
            db: Database session
            account_id: Account ID
            instance_id: Instance ID
            user_id: User ID
            hostname: Instance hostname
            ip_address: Client IP
            user_agent: Client user agent

        Returns:
            Created AuditEvent
        """
        return AuditService.log_event(
            db=db,
            account_id=account_id,
            action="instance_deleted",
            resource_type="instance",
            resource_id=str(instance_id),
            user_id=user_id,
            details={"hostname": hostname},
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_instance_action(
        db: Session,
        account_id: UUID,
        instance_id: UUID,
        action: str,
        user_id: Optional[UUID] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditEvent:
        """
        Log instance lifecycle action (start, stop, reboot, etc).

        Args:
            db: Database session
            account_id: Account ID
            instance_id: Instance ID
            action: Action type (start, stop, reboot, etc)
            user_id: User ID
            ip_address: Client IP
            user_agent: Client user agent

        Returns:
            Created AuditEvent
        """
        return AuditService.log_event(
            db=db,
            account_id=account_id,
            action=f"instance_{action}",
            resource_type="instance",
            resource_id=str(instance_id),
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_user_registered(
        db: Session,
        account_id: UUID,
        user_id: UUID,
        email: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditEvent:
        """
        Log user registration event.

        Args:
            db: Database session
            account_id: Account ID
            user_id: User ID
            email: User email
            ip_address: Client IP
            user_agent: Client user agent

        Returns:
            Created AuditEvent
        """
        return AuditService.log_event(
            db=db,
            account_id=account_id,
            action="user_registered",
            resource_type="user",
            resource_id=str(user_id),
            user_id=user_id,
            details={"email": email},
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_user_login(
        db: Session,
        account_id: UUID,
        user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditEvent:
        """
        Log user login event.

        Args:
            db: Database session
            account_id: Account ID
            user_id: User ID
            ip_address: Client IP
            user_agent: Client user agent

        Returns:
            Created AuditEvent
        """
        return AuditService.log_event(
            db=db,
            account_id=account_id,
            action="user_login",
            resource_type="user",
            resource_id=str(user_id),
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )


audit_service = AuditService()
