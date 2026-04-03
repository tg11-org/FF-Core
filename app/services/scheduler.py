"""
Scheduler service for node selection and capacity planning.
"""
from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session

from app.db.models import Node, Plan


class SchedulerService:
    """
    Selects appropriate nodes for instance placement.

    Considers node capacity, specialization, and load.
    """

    @staticmethod
    def select_node(
        db: Session,
        plan: Plan,
    ) -> Optional[Node]:
        """
        Select a suitable node for instance placement.

        Args:
            db: Database session
            plan: Plan to provision

        Returns:
            Selected node or None if no suitable node found.
        """
        # TODO: Implement real scheduling logic considering:
        # - Available capacity
        # - Node specialization/role
        # - Affinity rules
        # - Load balancing

        # For now: return first online "general" role node with enough capacity
        available_vcpu = Node.total_vcpu - Node.reserved_vcpu
        available_ram = Node.total_ram_mb - Node.reserved_ram_mb
        available_disk = Node.total_disk_gb - Node.reserved_disk_gb

        node = (
            db.query(Node)
            .filter(
                Node.status == "online",
                Node.role == "general",
                available_vcpu >= plan.vcpu,
                available_ram >= plan.ram_mb,
                available_disk >= plan.disk_gb,
            )
            .first()
        )

        return node


scheduler_service = SchedulerService()
