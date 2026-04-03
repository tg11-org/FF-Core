"""
Scheduler service for node selection and capacity planning.
"""
from typing import Optional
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
        # Query online nodes then score in Python to keep scheduling policy explicit.
        candidate_nodes = db.query(Node).filter(Node.status == "online").all()
        if not candidate_nodes:
            return None

        eligible_nodes = [
            node
            for node in candidate_nodes
            if (node.total_vcpu - node.reserved_vcpu) >= plan.vcpu
            and (node.total_ram_mb - node.reserved_ram_mb) >= plan.ram_mb
            and (node.total_disk_gb - node.reserved_disk_gb) >= plan.disk_gb
        ]
        if not eligible_nodes:
            return None

        preferred_roles = SchedulerService._preferred_roles_for_plan(plan)
        role_filtered = [n for n in eligible_nodes if n.role in preferred_roles]
        nodes_to_score = role_filtered if role_filtered else eligible_nodes

        return min(nodes_to_score, key=lambda node: SchedulerService._score_node(node, plan))

    @staticmethod
    def _preferred_roles_for_plan(plan: Plan) -> list[str]:
        """Return ordered role preference for the given plan family."""
        family = (plan.family or "").lower()
        if family == "hr":
            return ["highram", "general"]
        if family == "hc":
            return ["highcpu", "general"]
        if family == "storage":
            return ["storage", "general"]
        return ["general", "highram", "highcpu", "storage"]

    @staticmethod
    def _score_node(node: Node, plan: Plan) -> tuple[float, str]:
        """
        Compute post-allocation utilization score.

        Lower scores are preferred. We use weighted utilization and node name
        as deterministic tie-breaker.
        """
        cpu_util = (node.reserved_vcpu + plan.vcpu) / max(node.total_vcpu, 1)
        ram_util = (node.reserved_ram_mb + plan.ram_mb) / max(node.total_ram_mb, 1)
        disk_util = (node.reserved_disk_gb + plan.disk_gb) / max(node.total_disk_gb, 1)
        score = (cpu_util * 0.45) + (ram_util * 0.35) + (disk_util * 0.20)
        return score, node.name


scheduler_service = SchedulerService()
