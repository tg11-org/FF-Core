"""
Job service module for queue operations.
"""
from typing import Dict, Any, Optional
from datetime import datetime
from uuid import UUID
import json
import logging

import redis

from sqlalchemy.orm import Session

from app.db.models import JobType, Job, JobStatus
from app.core.config import settings


logger = logging.getLogger(__name__)


class RedisQueueProducer:
    """Redis queue producer compatible with Pulse queue contracts."""

    def __init__(self, queue_url: str) -> None:
        """Initialize Redis client lazily from QUEUE_URL."""
        self.queue_url = queue_url
        self._client: Optional[redis.Redis] = None

    def _client_or_create(self) -> redis.Redis:
        """Get or create Redis client."""
        if self._client is None:
            self._client = redis.Redis.from_url(self.queue_url, decode_responses=True)
        return self._client

    def enqueue_job(
        self,
        job_id: str,
        job_type: str,
        payload: Dict[str, Any],
        priority: int = 0,
    ) -> bool:
        """
        Enqueue a job to the queue.

        Args:
            job_id: Unique job identifier
            job_type: Type of job (provision_instance, start_instance, etc)
            payload: Job payload as dict
            priority: Job priority (higher = more urgent)

        Returns:
            True if successfully enqueued, False otherwise.
        """
        try:
            client = self._client_or_create()
            queue_key = f"pulse:queue:{job_type}"
            instance_id = payload.get("instance_id")
            message = {
                "id": job_id,
                "type": job_type,
                "instance_id": instance_id,
                "payload": payload,
            }
            client.rpush(queue_key, json.dumps(message))
            logger.info("Enqueued job %s to %s", job_id, queue_key)
            return True
        except Exception as exc:
            logger.error("Failed to enqueue job %s (%s): %s", job_id, job_type, exc)
            return False

    def dequeue_job(self, queue_name: str) -> Optional[Dict[str, Any]]:
        """
        Dequeue a job from the queue. (Used by Pulse worker)

        Args:
            queue_name: Name of the queue to pull from

        Returns:
            Job payload dict or None if queue is empty.
        """
        try:
            client = self._client_or_create()
            value = client.lpop(queue_name)
            if value is None:
                return None
            return json.loads(value)
        except Exception as exc:
            logger.error("Failed to dequeue job from %s: %s", queue_name, exc)
            return None


# Global queue producer instance
queue_producer = RedisQueueProducer(settings.QUEUE_URL)


JOB_PRIORITY = {
    JobType.PROVISION_INSTANCE: 1,
    JobType.DELETE_INSTANCE: 1,
    JobType.START_INSTANCE: 2,
    JobType.STOP_INSTANCE: 2,
    JobType.REBOOT_INSTANCE: 2,
    JobType.RESIZE_INSTANCE: 3,
    JobType.SYNC_STATE: 4,
    JobType.BACKUP_INSTANCE: 5,
}


def build_instance_job_payload(
    operation: JobType,
    instance_id: str,
    **extra: Any,
) -> Dict[str, Any]:
    """Build a normalized payload consumed by Pulse workers."""
    payload: Dict[str, Any] = {
        "operation": operation.value,
        "instance_id": instance_id,
    }
    payload.update(extra)
    return payload


def enqueue_instance_operation(
    job_id: str,
    operation: JobType,
    payload: Dict[str, Any],
    priority: Optional[int] = None,
) -> bool:
    """Enqueue any instance-related operation using the shared schema."""
    return queue_producer.enqueue_job(
        job_id=job_id,
        job_type=operation.value,
        payload=payload,
        priority=priority if priority is not None else JOB_PRIORITY.get(operation, 0),
    )


def enqueue_provision_job(
    job_id: str,
    instance_id: str,
    plan_id: str,
    node_id: str,
    hostname: str,
) -> bool:
    """
    Enqueue a provision_instance job.

    Args:
        job_id: Job ID
        instance_id: Instance ID to provision
        plan_id: Plan ID
        node_id: Node ID
        hostname: Hostname for instance

    Returns:
        True if enqueued successfully.
    """
    payload = build_instance_job_payload(
        operation=JobType.PROVISION_INSTANCE,
        instance_id=instance_id,
        plan_id=plan_id,
        node_id=node_id,
        hostname=hostname,
    )
    return enqueue_instance_operation(
        job_id=job_id,
        operation=JobType.PROVISION_INSTANCE,
        payload=payload,
    )


class JobService:
    """
    Service for job management (internal - used by Pulse).
    """

    @staticmethod
    def get_job(db: Session, job_id: UUID) -> Optional[Job]:
        """
        Get job by ID (internal endpoint for Pulse).

        Args:
            db: Database session
            job_id: Job ID

        Returns:
            Job or None if not found
        """
        return db.query(Job).filter(Job.id == job_id).first()

    @staticmethod
    def update_job(
        db: Session,
        job_id: UUID,
        status: Optional[str] = None,
        error_text: Optional[str] = None,
        started_at: Optional[datetime] = None,
        finished_at: Optional[datetime] = None,
    ) -> Job:
        """
        Update job status and metadata (internal endpoint for Pulse).

        Used by Pulse workers to mark jobs as running, succeeded, or failed.

        Args:
            db: Database session
            job_id: Job ID
            status: New job status
            error_text: Error message if failed
            started_at: Timestamp when job started
            finished_at: Timestamp when job finished

        Returns:
            Updated Job

        Raises:
            ValueError: If job not found
        """
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            raise ValueError(f"Job {job_id} not found")

        if status is not None:
            job.status = status
        if error_text is not None:
            job.error_text = error_text
        if started_at is not None:
            job.started_at = started_at
        if finished_at is not None:
            job.finished_at = finished_at

        db.add(job)
        db.commit()
        return job

    @staticmethod
    def mark_job_running(db: Session, job_id: UUID) -> Job:
        """
        Mark a job as running.

        Args:
            db: Database session
            job_id: Job ID

        Returns:
            Updated Job
        """
        return JobService.update_job(
            db=db,
            job_id=job_id,
            status=JobStatus.RUNNING,
            started_at=datetime.utcnow(),
        )

    @staticmethod
    def mark_job_succeeded(db: Session, job_id: UUID) -> Job:
        """
        Mark a job as succeeded.

        Args:
            db: Database session
            job_id: Job ID

        Returns:
            Updated Job
        """
        return JobService.update_job(
            db=db,
            job_id=job_id,
            status=JobStatus.SUCCEEDED,
            finished_at=datetime.utcnow(),
        )

    @staticmethod
    def mark_job_failed(db: Session, job_id: UUID, error_text: str) -> Job:
        """
        Mark a job as failed with error message.

        Args:
            db: Database session
            job_id: Job ID
            error_text: Error message

        Returns:
            Updated Job
        """
        return JobService.update_job(
            db=db,
            job_id=job_id,
            status=JobStatus.FAILED,
            error_text=error_text,
            finished_at=datetime.utcnow(),
        )


job_service = JobService()
