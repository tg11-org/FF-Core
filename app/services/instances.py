"""
Instance service module for business logic.
"""
from uuid import UUID, uuid4
from typing import Optional, List
from sqlalchemy.orm import Session

from app.db.models import Instance, Job, Plan, InstanceStatus, JobStatus, JobType
from app.services.scheduler import scheduler_service
from app.services.jobs import enqueue_instance_operation, build_instance_job_payload


class InstanceService:
    """
    Service for instance operations and state management.
    """

    @staticmethod
    def create_instance(
        db: Session,
        account_id: UUID,
        plan_id: UUID,
        hostname: str,
    ) -> tuple[Instance, Job]:
        """
        Create a new instance and associated provision job.

        Validates plan exists, selects node, creates DB records, and enqueues job.

        Args:
            db: Database session
            account_id: Account ID creating instance
            plan_id: Plan ID to use
            hostname: Instance hostname

        Returns:
            Tuple of (created Instance, created Job)

        Raises:
            ValueError: If plan not found or no suitable node available.
        """
        # Validate plan exists
        plan = db.query(Plan).filter(Plan.id == plan_id).first()
        if not plan:
            raise ValueError(f"Plan {plan_id} not found")

        # Enforce per-account hostname uniqueness for active resources.
        existing = (
            db.query(Instance)
            .filter(Instance.account_id == account_id, Instance.hostname == hostname)
            .first()
        )
        if existing and existing.status not in (InstanceStatus.DELETED, InstanceStatus.DELETING):
            raise ValueError(f"Hostname '{hostname}' is already in use")

        # Select node for placement
        node = scheduler_service.select_node(db, plan)
        if not node:
            raise ValueError("No suitable node available for provisioning")

        # Create instance record
        instance = Instance(
            account_id=account_id,
            plan_id=plan_id,
            node_id=node.id,
            kind=plan.instance_type if plan.instance_type in ("vm", "ct") else "vm",
            hostname=hostname,
            status=InstanceStatus.PROVISIONING,
            vcpu=plan.vcpu,
            ram_mb=plan.ram_mb,
            disk_gb=plan.disk_gb,
        )
        db.add(instance)
        db.flush()  # Get instance.id without committing

        # Create job record
        job = Job(
            instance_id=instance.id,
            type=JobType.PROVISION_INSTANCE,
            status=JobStatus.QUEUED,
            payload_json=build_instance_job_payload(
                operation=JobType.PROVISION_INSTANCE,
                instance_id=str(instance.id),
                account_id=str(account_id),
                plan_id=str(plan_id),
                node_id=str(node.id),
                hostname=hostname,
                kind=instance.kind,
            ),
        )
        db.add(job)
        db.flush()

        # Enqueue job to queue/broker
        if not enqueue_instance_operation(
            job_id=str(job.id),
            operation=JobType.PROVISION_INSTANCE,
            payload=job.payload_json,
        ):
            raise RuntimeError("Failed to enqueue provision job")

        # Commit transaction
        db.commit()

        return instance, job

    @staticmethod
    def list_instances(
        db: Session,
        account_id: UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[List[Instance], int]:
        """
        List instances for an account.

        Args:
            db: Database session
            account_id: Account ID
            skip: Number of records to skip (pagination)
            limit: Maximum records to return

        Returns:
            Tuple of (instances list, total count)
        """
        query = db.query(Instance).filter(Instance.account_id == account_id)
        total = query.count()
        instances = query.offset(skip).limit(limit).all()
        return instances, total

    @staticmethod
    def get_instance(
        db: Session,
        account_id: UUID,
        instance_id: UUID,
    ) -> Optional[Instance]:
        """
        Get a single instance by ID (ownership check).

        Args:
            db: Database session
            account_id: Account ID (ownership verification)
            instance_id: Instance ID

        Returns:
            Instance or None if not found or not owned by account

        Raises:
            ValueError: If instance not owned by account
        """
        instance = db.query(Instance).filter(Instance.id == instance_id).first()
        if not instance:
            return None

        if instance.account_id != account_id:
            raise ValueError("Unauthorized: instance not owned by account")

        return instance

    @staticmethod
    def delete_instance(
        db: Session,
        account_id: UUID,
        instance_id: UUID,
    ) -> Job:
        """
        Delete an instance (enqueue deletion job).

        Args:
            db: Database session
            account_id: Account ID (ownership verification)
            instance_id: Instance ID

        Returns:
            Created deletion job

        Raises:
            ValueError: If instance not found or not owned by account
        """
        instance = InstanceService.get_instance(db, account_id, instance_id)
        if not instance:
            raise ValueError(f"Instance {instance_id} not found")

        # Update instance status
        instance.status = InstanceStatus.DELETING
        db.add(instance)
        db.flush()

        # Create deletion job
        job = Job(
            instance_id=instance.id,
            type=JobType.DELETE_INSTANCE,
            status=JobStatus.QUEUED,
            payload_json=build_instance_job_payload(
                operation=JobType.DELETE_INSTANCE,
                instance_id=str(instance_id),
                account_id=str(account_id),
                provider_ref=instance.provider_ref,
            ),
        )
        db.add(job)

        if not enqueue_instance_operation(
            job_id=str(job.id),
            operation=JobType.DELETE_INSTANCE,
            payload=job.payload_json,
        ):
            raise RuntimeError("Failed to enqueue delete job")

        db.commit()

        return job

    @staticmethod
    def start_instance(
        db: Session,
        account_id: UUID,
        instance_id: UUID,
    ) -> Job:
        """
        Start a stopped instance (enqueue start job).

        Args:
            db: Database session
            account_id: Account ID
            instance_id: Instance ID

        Returns:
            Created start job

        Raises:
            ValueError: If instance not found or not owned by account
        """
        instance = InstanceService.get_instance(db, account_id, instance_id)
        if not instance:
            raise ValueError(f"Instance {instance_id} not found")

        # Create start job
        job = Job(
            instance_id=instance.id,
            type=JobType.START_INSTANCE,
            status=JobStatus.QUEUED,
            payload_json=build_instance_job_payload(
                operation=JobType.START_INSTANCE,
                instance_id=str(instance_id),
                account_id=str(account_id),
                provider_ref=instance.provider_ref,
            ),
        )
        db.add(job)

        if not enqueue_instance_operation(
            job_id=str(job.id),
            operation=JobType.START_INSTANCE,
            payload=job.payload_json,
        ):
            raise RuntimeError("Failed to enqueue start job")

        db.commit()

        return job

    @staticmethod
    def stop_instance(
        db: Session,
        account_id: UUID,
        instance_id: UUID,
    ) -> Job:
        """
        Stop a running instance (enqueue stop job).

        Args:
            db: Database session
            account_id: Account ID
            instance_id: Instance ID

        Returns:
            Created stop job

        Raises:
            ValueError: If instance not found or not owned by account
        """
        instance = InstanceService.get_instance(db, account_id, instance_id)
        if not instance:
            raise ValueError(f"Instance {instance_id} not found")

        # Create stop job
        job = Job(
            instance_id=instance.id,
            type=JobType.STOP_INSTANCE,
            status=JobStatus.QUEUED,
            payload_json=build_instance_job_payload(
                operation=JobType.STOP_INSTANCE,
                instance_id=str(instance_id),
                account_id=str(account_id),
                provider_ref=instance.provider_ref,
            ),
        )
        db.add(job)

        if not enqueue_instance_operation(
            job_id=str(job.id),
            operation=JobType.STOP_INSTANCE,
            payload=job.payload_json,
        ):
            raise RuntimeError("Failed to enqueue stop job")

        db.commit()

        return job

    @staticmethod
    def reboot_instance(
        db: Session,
        account_id: UUID,
        instance_id: UUID,
    ) -> Job:
        """
        Reboot a running instance (enqueue reboot job).

        Args:
            db: Database session
            account_id: Account ID
            instance_id: Instance ID

        Returns:
            Created reboot job

        Raises:
            ValueError: If instance not found or not owned by account
        """
        instance = InstanceService.get_instance(db, account_id, instance_id)
        if not instance:
            raise ValueError(f"Instance {instance_id} not found")

        # Create reboot job
        job = Job(
            instance_id=instance.id,
            type=JobType.REBOOT_INSTANCE,
            status=JobStatus.QUEUED,
            payload_json=build_instance_job_payload(
                operation=JobType.REBOOT_INSTANCE,
                instance_id=str(instance_id),
                account_id=str(account_id),
                provider_ref=instance.provider_ref,
            ),
        )
        db.add(job)

        if not enqueue_instance_operation(
            job_id=str(job.id),
            operation=JobType.REBOOT_INSTANCE,
            payload=job.payload_json,
        ):
            raise RuntimeError("Failed to enqueue reboot job")

        db.commit()

        return job

    @staticmethod
    def get_instance_internal(
        db: Session,
        instance_id: UUID,
    ) -> Optional[Instance]:
        """
        Get instance by ID (internal - no ownership check).

        Used by Pulse and internal services to fetch instance details.

        Args:
            db: Database session
            instance_id: Instance ID

        Returns:
            Instance or None if not found
        """
        return db.query(Instance).filter(Instance.id == instance_id).first()

    @staticmethod
    def update_instance(
        db: Session,
        instance_id: UUID,
        status: Optional[str] = None,
        provider_ref: Optional[str] = None,
        primary_ip: Optional[str] = None,
    ) -> Instance:
        """
        Update instance status and details (internal endpoint for Pulse).

        Args:
            db: Database session
            instance_id: Instance ID
            status: New status
            provider_ref: Provider reference (VMID/CTID)
            primary_ip: Primary IP address

        Returns:
            Updated Instance

        Raises:
            ValueError: If instance not found
        """
        instance = db.query(Instance).filter(Instance.id == instance_id).first()
        if not instance:
            raise ValueError(f"Instance {instance_id} not found")

        if status is not None:
            instance.status = status
        if provider_ref is not None:
            instance.provider_ref = provider_ref
        if primary_ip is not None:
            instance.primary_ip = primary_ip

        db.add(instance)
        db.commit()
        return instance


instance_service = InstanceService()
