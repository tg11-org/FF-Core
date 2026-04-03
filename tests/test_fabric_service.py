"""
Tests for FabricService integration layer.

Validates that FabricService correctly wraps Fabric provider calls
with proper error handling and data mapping.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from app.services.fabric import FabricService
from fabric.models import (
    CreateInstanceResult, InstanceStatusResult, TaskStatusResult,
    InstanceStatus, InstanceKind
)
from fabric.exceptions import ProviderError, InstanceNotFound, OperationFailed


@pytest.fixture
def fabric_service():
    """Create FabricService instance with mocked Fabric provider."""
    service = FabricService()
    service.fabric = Mock()
    return service


@pytest.fixture
def sample_create_result():
    """Sample CreateInstanceResult from Fabric."""
    return CreateInstanceResult(
        provider_ref="lxc:pve-node-1:100",
        node_id="pve-node-1",
        kind=InstanceKind.CONTAINER,
        status=InstanceStatus.PROVISIONING,
        created_at=datetime.now(),
    )


@pytest.fixture
def sample_status_result():
    """Sample InstanceStatusResult from Fabric."""
    return InstanceStatusResult(
        provider_ref="lxc:pve-node-1:100",
        node_id="pve-node-1",
        kind=InstanceKind.CONTAINER,
        hostname="web-server-1",
        status=InstanceStatus.RUNNING,
        memory_mb=2048,
        cores=4,
        disk_gb=50,
        ip_address="192.168.1.100",
        uptime_seconds=3600,
        last_updated=datetime.now(),
    )


@pytest.fixture
def sample_task_result():
    """Sample TaskStatusResult from Fabric."""
    return TaskStatusResult(
        task_id="UPID:pve-node-1:1234:abc123",
        status="stopped",
        progress_percent=100,
        exit_status=0,
        error_message=None,
        started_at=datetime.now(),
        completed_at=datetime.now(),
    )


class TestFabricServiceInitialization:
    """Test FabricService initialization and configuration."""

    def test_singleton_pattern(self):
        """Service should return same instance."""
        service1 = FabricService()
        service2 = FabricService()
        assert service1 is service2

    def test_is_configured_false_when_not_initialized(self):
        """Should return False when Fabric provider not configured."""
        service = FabricService()
        service.fabric = None
        assert not service.is_configured()

    def test_is_configured_true_when_initialized(self):
        """Should return True when Fabric provider is set."""
        service = FabricService()
        service.fabric = Mock()
        assert service.is_configured()

    def test_configure_proxmox(self):
        """Should configure Proxmox connection."""
        with patch('app.services.fabric.ProxmoxFabric') as MockProxmox:
            mock_instance = Mock()
            MockProxmox.return_value = mock_instance

            FabricService.configure_proxmox(
                proxmox_url="https://pve.example.com:8006",
                api_token="test-token",
                verify_ssl=False,
                timeout_seconds=60,
            )

            MockProxmox.assert_called_once_with(
                proxmox_url="https://pve.example.com:8006",
                api_token="test-token",
                verify_ssl=False,
                timeout_seconds=60,
            )

    def test_configure_proxmox_updates_existing(self):
        """Configuring again should update the instance."""
        service = FabricService()
        old_fabric = service.fabric

        with patch('app.services.fabric.ProxmoxFabric'):
            FabricService.configure_proxmox(
                proxmox_url="https://pve.example.com:8006",
                api_token="new-token",
            )

        # Should have new instance
        assert service.fabric != old_fabric


class TestCreateContainerOperation:
    """Test create_container service method."""

    def test_create_container_success(self, fabric_service, sample_create_result):
        """Should call Fabric and return formatted result."""
        fabric_service.fabric.create_container.return_value = sample_create_result

        result = fabric_service.create_container(
            node_id="pve-node-1",
            hostname="web-server-1",
            memory_mb=2048,
            cores=4,
            storage_gb=50,
            password="test",
            template_id="debian-11",
        )

        assert result["provider_ref"] == "lxc:pve-node-1:100"
        assert result["node_id"] == "pve-node-1"
        assert result["kind"] == "container"
        assert result["status"] == "provisioning"
        assert "created_at" in result

    def test_create_container_not_configured(self, fabric_service):
        """Should raise ValueError when Fabric not configured."""
        fabric_service.fabric = None

        with pytest.raises(ValueError, match="Fabric provider not configured"):
            fabric_service.create_container(
                node_id="pve-node-1",
                hostname="web-server-1",
                memory_mb=2048,
                cores=4,
                storage_gb=50,
            )

    def test_create_container_provider_error(self, fabric_service):
        """Should map ProviderError to OperationFailed."""
        fabric_service.fabric.create_container.side_effect = ProviderError(
            message="Quota exceeded",
            provider_code="EQMEM",
            provider_detail="Insufficient memory",
        )

        with pytest.raises(OperationFailed) as exc_info:
            fabric_service.create_container(
                node_id="pve-node-1",
                hostname="web-server-1",
                memory_mb=2048,
                cores=4,
                storage_gb=50,
            )

        assert exc_info.value.operation == "create_container"
        assert "Insufficient memory" in str(exc_info.value)

    def test_create_container_passes_all_kwargs(self, fabric_service, sample_create_result):
        """Should pass all additional kwargs to Fabric."""
        fabric_service.fabric.create_container.return_value = sample_create_result

        fabric_service.create_container(
            node_id="pve-node-1",
            hostname="web-server-1",
            memory_mb=2048,
            cores=4,
            storage_gb=50,
            password="secret",
            ssh_key="ssh-rsa AAAA...",
            network="vlan100",
            template_id="debian-11",
            description="Test container",
        )

        # Verify the call was made
        call_args = fabric_service.fabric.create_container.call_args[0][0]
        assert call_args.password == "secret"
        assert call_args.ssh_key == "ssh-rsa AAAA..."
        assert call_args.network == "vlan100"
        assert call_args.template_id == "debian-11"
        assert call_args.description == "Test container"


class TestCreateVMOperation:
    """Test create_vm service method."""

    def test_create_vm_success(self, fabric_service):
        """Should call Fabric and return formatted result."""
        vm_result = CreateInstanceResult(
            provider_ref="qemu:pve-node-1:200",
            node_id="pve-node-1",
            kind=InstanceKind.VM,
            status=InstanceStatus.PROVISIONING,
            created_at=datetime.now(),
        )
        fabric_service.fabric.create_vm.return_value = vm_result

        result = fabric_service.create_vm(
            node_id="pve-node-1",
            hostname="web-vm-1",
            memory_mb=4096,
            cores=8,
            storage_gb=100,
        )

        assert result["provider_ref"] == "qemu:pve-node-1:200"
        assert result["kind"] == "vm"

    def test_create_vm_not_configured(self, fabric_service):
        """Should raise ValueError when Fabric not configured."""
        fabric_service.fabric = None

        with pytest.raises(ValueError, match="Fabric provider not configured"):
            fabric_service.create_vm(
                node_id="pve-node-1",
                hostname="web-vm-1",
                memory_mb=4096,
                cores=8,
                storage_gb=100,
            )


class TestInstanceLifecycleOperations:
    """Test instance lifecycle operations (start, stop, reboot)."""

    def test_start_instance_success(self, fabric_service, sample_status_result):
        """Should start instance and return status."""
        fabric_service.fabric.start_instance.return_value = sample_status_result

        result = fabric_service.start_instance("lxc:pve-node-1:100")

        assert result["provider_ref"] == "lxc:pve-node-1:100"
        assert result["status"] == "running"
        assert result["uptime_seconds"] == 3600

    def test_start_instance_not_found(self, fabric_service):
        """Should propagate InstanceNotFound."""
        fabric_service.fabric.start_instance.side_effect = InstanceNotFound(
            provider_ref="lxc:pve-node-1:999"
        )

        with pytest.raises(InstanceNotFound):
            fabric_service.start_instance("lxc:pve-node-1:999")

    def test_start_instance_provider_error(self, fabric_service):
        """Should map ProviderError to OperationFailed."""
        fabric_service.fabric.start_instance.side_effect = ProviderError(
            message="Operation timeout",
            provider_code="ETIMEOUT",
        )

        with pytest.raises(OperationFailed) as exc_info:
            fabric_service.start_instance("lxc:pve-node-1:100")

        assert exc_info.value.operation == "start_instance"

    def test_stop_instance_success(self, fabric_service, sample_status_result):
        """Should stop instance and return status."""
        stopped_result = sample_status_result
        stopped_result.status = InstanceStatus.STOPPED
        fabric_service.fabric.stop_instance.return_value = stopped_result

        result = fabric_service.stop_instance("lxc:pve-node-1:100")

        assert result["status"] == "stopped"

    def test_reboot_instance_success(self, fabric_service, sample_status_result):
        """Should reboot instance and return status."""
        fabric_service.fabric.reboot_instance.return_value = sample_status_result

        result = fabric_service.reboot_instance("lxc:pve-node-1:100")

        assert result["provider_ref"] == "lxc:pve-node-1:100"


class TestDeleteOperation:
    """Test delete_instance operation."""

    def test_delete_instance_success(self, fabric_service):
        """Should delete instance successfully."""
        fabric_service.fabric.delete_instance.return_value = None

        fabric_service.delete_instance("lxc:pve-node-1:100")

        fabric_service.fabric.delete_instance.assert_called_once_with(
            "lxc:pve-node-1:100"
        )

    def test_delete_instance_not_found(self, fabric_service):
        """Should propagate InstanceNotFound."""
        fabric_service.fabric.delete_instance.side_effect = InstanceNotFound(
            provider_ref="lxc:pve-node-1:999"
        )

        with pytest.raises(InstanceNotFound):
            fabric_service.delete_instance("lxc:pve-node-1:999")

    def test_delete_instance_provider_error(self, fabric_service):
        """Should map ProviderError to OperationFailed."""
        fabric_service.fabric.delete_instance.side_effect = ProviderError(
            message="Permission denied",
            provider_code="EPERM",
        )

        with pytest.raises(OperationFailed) as exc_info:
            fabric_service.delete_instance("lxc:pve-node-1:100")

        assert exc_info.value.operation == "delete_instance"


class TestStatusQueries:
    """Test status query operations."""

    def test_get_instance_status_success(self, fabric_service, sample_status_result):
        """Should return formatted status information."""
        fabric_service.fabric.get_instance_status.return_value = sample_status_result

        result = fabric_service.get_instance_status("lxc:pve-node-1:100")

        assert result["provider_ref"] == "lxc:pve-node-1:100"
        assert result["hostname"] == "web-server-1"
        assert result["status"] == "running"
        assert result["memory_mb"] == 2048
        assert result["cores"] == 4
        assert result["disk_gb"] == 50
        assert result["ip_address"] == "192.168.1.100"
        assert result["uptime_seconds"] == 3600

    def test_get_instance_status_not_found(self, fabric_service):
        """Should propagate InstanceNotFound."""
        fabric_service.fabric.get_instance_status.side_effect = InstanceNotFound(
            provider_ref="lxc:pve-node-1:999"
        )

        with pytest.raises(InstanceNotFound):
            fabric_service.get_instance_status("lxc:pve-node-1:999")

    def test_get_task_status_success(self, fabric_service, sample_task_result):
        """Should return formatted task status."""
        fabric_service.fabric.get_task_status.return_value = sample_task_result

        result = fabric_service.get_task_status("UPID:pve-node-1:1234:abc123")

        assert result["task_id"] == "UPID:pve-node-1:1234:abc123"
        assert result["status"] == "stopped"
        assert result["progress_percent"] == 100
        assert result["exit_status"] == 0
        assert result["error_message"] is None

    def test_get_task_status_with_error(self, fabric_service):
        """Should include error message in result."""
        error_result = TaskStatusResult(
            task_id="UPID:pve-node-1:1234:abc123",
            status="failed",
            progress_percent=50,
            exit_status=1,
            error_message="Operation failed: insufficient disk space",
            started_at=datetime.now(),
            completed_at=datetime.now(),
        )
        fabric_service.fabric.get_task_status.return_value = error_result

        result = fabric_service.get_task_status("UPID:pve-node-1:1234:abc123")

        assert result["status"] == "failed"
        assert result["exit_status"] == 1
        assert "insufficient disk space" in result["error_message"]


class TestCloneTemplateOperation:
    """Test clone_template operation."""

    def test_clone_template_success(self, fabric_service):
        """Should clone template and return new provider_ref."""
        fabric_service.fabric.clone_template.return_value = "lxc:pve-node-1:101"

        result = fabric_service.clone_template(
            node_id="pve-node-1",
            template_id="debian-11",
            new_name="web-server-2",
        )

        assert result == "lxc:pve-node-1:101"

    def test_clone_template_not_found(self, fabric_service):
        """Should propagate InstanceNotFound."""
        fabric_service.fabric.clone_template.side_effect = InstanceNotFound(
            provider_ref="debian-11"
        )

        with pytest.raises(InstanceNotFound):
            fabric_service.clone_template(
                node_id="pve-node-1",
                template_id="debian-11",
                new_name="web-server-2",
            )

    def test_clone_template_provider_error(self, fabric_service):
        """Should map ProviderError to OperationFailed."""
        fabric_service.fabric.clone_template.side_effect = ProviderError(
            message="Template locked",
            provider_code="ELOCKED",
        )

        with pytest.raises(OperationFailed) as exc_info:
            fabric_service.clone_template(
                node_id="pve-node-1",
                template_id="debian-11",
                new_name="web-server-2",
            )

        assert exc_info.value.operation == "clone_template"


class TestErrorMappingConsistency:
    """Test that error mapping is consistent across all operations."""

    @pytest.mark.parametrize("method_name,args", [
        ("start_instance", ("lxc:pve-node-1:100",)),
        ("stop_instance", ("lxc:pve-node-1:100",)),
        ("reboot_instance", ("lxc:pve-node-1:100",)),
    ])
    def test_provider_error_mapping(self, fabric_service, method_name, args):
        """All lifecycle methods should map ProviderError to OperationFailed."""
        getattr(fabric_service.fabric, method_name).side_effect = ProviderError(
            message="Test error",
            provider_code="ETEST",
        )

        with pytest.raises(OperationFailed):
            getattr(fabric_service, method_name)(*args)

    def test_not_configured_error_consistency(self, fabric_service):
        """All methods should raise ValueError when not configured."""
        fabric_service.fabric = None

        methods_to_test = [
            ("create_container", {
                "node_id": "pve-node-1",
                "hostname": "test",
                "memory_mb": 2048,
                "cores": 4,
                "storage_gb": 50,
            }),
            ("start_instance", {"provider_ref": "lxc:pve-node-1:100"}),
            ("stop_instance", {"provider_ref": "lxc:pve-node-1:100"}),
            ("get_instance_status", {"provider_ref": "lxc:pve-node-1:100"}),
        ]

        for method_name, kwargs in methods_to_test:
            with pytest.raises(ValueError, match="Fabric provider not configured"):
                getattr(fabric_service, method_name)(**kwargs)
