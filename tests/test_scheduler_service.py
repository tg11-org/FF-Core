"""Unit tests for scheduler node selection policy."""

from types import SimpleNamespace

from app.services.scheduler import SchedulerService


class _QueryListStub:
    def __init__(self, nodes):
        self.nodes = nodes

    def filter(self, *args, **kwargs):
        return self

    def all(self):
        return self.nodes


class _DBStub:
    def __init__(self, nodes):
        self.nodes = nodes

    def query(self, model):
        return _QueryListStub(self.nodes)


def _node(name, role, total_vcpu, reserved_vcpu, total_ram_mb, reserved_ram_mb, total_disk_gb, reserved_disk_gb):
    return SimpleNamespace(
        name=name,
        role=role,
        status="online",
        total_vcpu=total_vcpu,
        reserved_vcpu=reserved_vcpu,
        total_ram_mb=total_ram_mb,
        reserved_ram_mb=reserved_ram_mb,
        total_disk_gb=total_disk_gb,
        reserved_disk_gb=reserved_disk_gb,
    )


def test_select_node_prefers_family_role_when_available():
    plan = SimpleNamespace(family="hr", vcpu=4, ram_mb=4096, disk_gb=40)
    nodes = [
        _node("general-a", "general", 32, 8, 64000, 12000, 1000, 200),
        _node("ram-a", "highram", 32, 8, 128000, 16000, 1000, 200),
    ]

    selected = SchedulerService.select_node(_DBStub(nodes), plan)

    assert selected.name == "ram-a"


def test_select_node_falls_back_when_preferred_role_missing():
    plan = SimpleNamespace(family="hc", vcpu=4, ram_mb=4096, disk_gb=40)
    nodes = [
        _node("general-a", "general", 32, 8, 64000, 12000, 1000, 200),
        _node("general-b", "general", 32, 4, 64000, 8000, 1000, 100),
    ]

    selected = SchedulerService.select_node(_DBStub(nodes), plan)

    assert selected.name == "general-b"


def test_select_node_returns_none_when_capacity_insufficient():
    plan = SimpleNamespace(family="balanced", vcpu=16, ram_mb=64000, disk_gb=500)
    nodes = [
        _node("small-a", "general", 8, 4, 16000, 4000, 100, 20),
        _node("small-b", "highcpu", 8, 2, 16000, 2000, 120, 10),
    ]

    selected = SchedulerService.select_node(_DBStub(nodes), plan)

    assert selected is None
