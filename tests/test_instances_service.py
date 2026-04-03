"""Unit tests for instance service queueing and payload behavior."""

from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import Mock, patch

import pytest

from app.db.models import InstanceStatus, JobType
from app.services.instances import InstanceService


class _QueryStub:
    def __init__(self, result):
        self._result = result

    def filter(self, *args, **kwargs):
        return self

    def first(self):
        return self._result


class _DBStub:
    def __init__(self, plan, existing_instance, node):
        self._plan = plan
        self._existing_instance = existing_instance
        self._node = node
        self.add = Mock()
        self.flush = Mock()
        self.commit = Mock()

    def query(self, model):
        model_name = model.__name__
        if model_name == "Plan":
            return _QueryStub(self._plan)
        if model_name == "Instance":
            return _QueryStub(self._existing_instance)
        raise AssertionError(f"Unexpected model queried: {model_name}")


@pytest.fixture
def plan_vm():
    return SimpleNamespace(
        id=uuid4(),
        vcpu=2,
        ram_mb=2048,
        disk_gb=30,
        family="balanced",
        instance_type="vm",
    )


@pytest.fixture
def node_general():
    return SimpleNamespace(id=uuid4(), name="pve-1")


def test_create_instance_enqueues_normalized_payload(plan_vm, node_general):
    db = _DBStub(plan=plan_vm, existing_instance=None, node=node_general)
    account_id = uuid4()

    with patch("app.services.instances.scheduler_service.select_node", return_value=node_general), patch(
        "app.services.instances.enqueue_instance_operation", return_value=True
    ) as enqueue_mock:
        instance, job = InstanceService.create_instance(
            db=db,
            account_id=account_id,
            plan_id=plan_vm.id,
            hostname="alpha-1",
        )

    assert instance.hostname == "alpha-1"
    assert instance.kind == "vm"
    assert job.type == JobType.PROVISION_INSTANCE
    assert job.payload_json["operation"] == JobType.PROVISION_INSTANCE.value
    assert job.payload_json["instance_id"] == str(instance.id)
    assert job.payload_json["account_id"] == str(account_id)
    assert job.payload_json["plan_id"] == str(plan_vm.id)
    assert job.payload_json["node_id"] == str(node_general.id)
    enqueue_mock.assert_called_once()


def test_create_instance_rejects_duplicate_hostname(plan_vm, node_general):
    existing_instance = SimpleNamespace(status=InstanceStatus.RUNNING)
    db = _DBStub(plan=plan_vm, existing_instance=existing_instance, node=node_general)

    with pytest.raises(ValueError, match="already in use"):
        InstanceService.create_instance(
            db=db,
            account_id=uuid4(),
            plan_id=plan_vm.id,
            hostname="dupe-host",
        )


def test_create_instance_allows_reuse_after_deleting(plan_vm, node_general):
    existing_instance = SimpleNamespace(status=InstanceStatus.DELETING)
    db = _DBStub(plan=plan_vm, existing_instance=existing_instance, node=node_general)

    with patch("app.services.instances.scheduler_service.select_node", return_value=node_general), patch(
        "app.services.instances.enqueue_instance_operation", return_value=True
    ):
        instance, _ = InstanceService.create_instance(
            db=db,
            account_id=uuid4(),
            plan_id=plan_vm.id,
            hostname="reusable-host",
        )

    assert instance.hostname == "reusable-host"


def test_create_instance_maps_unknown_plan_type_to_vm(node_general):
    plan = SimpleNamespace(
        id=uuid4(),
        vcpu=2,
        ram_mb=2048,
        disk_gb=30,
        family="balanced",
        instance_type="service",
    )
    db = _DBStub(plan=plan, existing_instance=None, node=node_general)

    with patch("app.services.instances.scheduler_service.select_node", return_value=node_general), patch(
        "app.services.instances.enqueue_instance_operation", return_value=True
    ):
        instance, _ = InstanceService.create_instance(
            db=db,
            account_id=uuid4(),
            plan_id=plan.id,
            hostname="fallback-kind",
        )

    assert instance.kind == "vm"
