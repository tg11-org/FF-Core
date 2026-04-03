"""
Fabric service module for infrastructure provider integration.

Provides Core with clean interface to Fabric infrastructure operations.
Handles provider lifecycle, configuration, and error mapping.
"""

import os
import logging
from typing import Dict, Optional
from uuid import UUID

from fabric import ProxmoxFabric, CreateContainerRequest, CreateVMRequest
from fabric.exceptions import ProviderError, InstanceNotFound, OperationFailed

logger = logging.getLogger(__name__)


class FabricService:
    """
    Service for managing infrastructure provider operations.

    Provides clean interface between Core and infrastructure providers (Fabric).
    Handles initialization, credential management, and error mapping.
    """

    # Singleton instance
    _instance: Optional["FabricService"] = None

    def __new__(cls):
        """Singleton pattern - return same instance."""
        if cls._instance is None:
            cls._instance = super(FabricService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """Initialize FabricService (only runs once)."""
        if self._initialized:
            return

        # Get Proxmox configuration from environment
        proxmox_url = os.getenv(
            "PROXMOX_URL",
            "https://proxmox.example.com:8006"
        )
        proxmox_token = os.getenv(
            "PROXMOX_API_TOKEN",
            ""
        )

        if not proxmox_token:
            logger.warning(
                "PROXMOX_API_TOKEN not configured. "
                "Set via environment variable or call configure_proxmox()."
            )
            self.fabric = None
        else:
            try:
                self.fabric = ProxmoxFabric(
                    proxmox_url=proxmox_url,
                    api_token=proxmox_token,
                    verify_ssl=os.getenv("PROXMOX_VERIFY_SSL", "true").lower() == "true",
                    timeout_seconds=int(os.getenv("PROXMOX_TIMEOUT", "30")),
                )
                logger.info(f"FabricService initialized for {proxmox_url}")
            except Exception as e:
                logger.error(f"Failed to initialize ProxmoxFabric: {e}")
                self.fabric = None

        self._initialized = True

    @classmethod
    def configure_proxmox(
        cls,
        proxmox_url: str,
        api_token: str,
        verify_ssl: bool = True,
        timeout_seconds: int = 30,
    ):
        """
        Configure Proxmox connection (call before using service).

        Args:
            proxmox_url: Proxmox API URL
            api_token: API token in format "user@realm!tokenid=..."
            verify_ssl: Whether to verify SSL certificates
            timeout_seconds: Request timeout
        """
        instance = cls()
        instance.fabric = ProxmoxFabric(
            proxmox_url=proxmox_url,
            api_token=api_token,
            verify_ssl=verify_ssl,
            timeout_seconds=timeout_seconds,
        )
        logger.info("FabricService proxmox configuration updated")

    def is_configured(self) -> bool:
        """Check if Fabric provider is configured."""
        return self.fabric is not None

    def create_container(
        self,
        node_id: str,
        hostname: str,
        memory_mb: int,
        cores: int,
        storage_gb: int,
        **kwargs,
    ) -> Dict[str, str]:
        """
        Create a container via Fabric.

        Args:
            node_id: Target node
            hostname: Container hostname
            memory_mb: Memory in MB
            cores: CPU cores
            storage_gb: Disk in GB
            **kwargs: Additional options (password, ssh_key, network, template_id)

        Returns:
            Dict with provider_ref, node_id, kind, status

        Raises:
            ValueError: If Fabric not configured
            OperationFailed: If creation fails
        """
        if not self.fabric:
            raise ValueError("Fabric provider not configured")

        try:
            request = CreateContainerRequest(
                node_id=node_id,
                hostname=hostname,
                memory_mb=memory_mb,
                cores=cores,
                storage_gb=storage_gb,
                password=kwargs.get("password"),
                ssh_key=kwargs.get("ssh_key"),
                network=kwargs.get("network"),
                template_id=kwargs.get("template_id"),
                description=kwargs.get("description"),
            )

            result = self.fabric.create_container(request)

            return {
                "provider_ref": result.provider_ref,
                "node_id": result.node_id,
                "kind": result.kind.value,
                "status": result.status.value,
                "created_at": result.created_at.isoformat(),
            }

        except ProviderError as e:
            logger.error(f"Provider error creating container: {e}")
            raise OperationFailed(
                operation="create_container",
                provider_ref=hostname,
                reason=str(e),
            )

    def create_vm(
        self,
        node_id: str,
        hostname: str,
        memory_mb: int,
        cores: int,
        storage_gb: int,
        **kwargs,
    ) -> Dict[str, str]:
        """
        Create a VM via Fabric.

        Args:
            node_id: Target node
            hostname: VM hostname
            memory_mb: Memory in MB
            cores: CPU cores
            storage_gb: Disk in GB
            **kwargs: Additional options

        Returns:
            Dict with provider_ref, node_id, kind, status

        Raises:
            ValueError: If Fabric not configured
            OperationFailed: If creation fails
        """
        if not self.fabric:
            raise ValueError("Fabric provider not configured")

        try:
            request = CreateVMRequest(
                node_id=node_id,
                hostname=hostname,
                memory_mb=memory_mb,
                cores=cores,
                storage_gb=storage_gb,
                template_id=kwargs.get("template_id"),
                description=kwargs.get("description"),
            )

            result = self.fabric.create_vm(request)

            return {
                "provider_ref": result.provider_ref,
                "node_id": result.node_id,
                "kind": result.kind.value,
                "status": result.status.value,
                "created_at": result.created_at.isoformat(),
            }

        except ProviderError as e:
            logger.error(f"Provider error creating VM: {e}")
            raise OperationFailed(
                operation="create_vm",
                provider_ref=hostname,
                reason=str(e),
            )

    def start_instance(self, provider_ref: str) -> Dict[str, str]:
        """
        Start an instance via Fabric.

        Args:
            provider_ref: Provider reference (from database)

        Returns:
            Dict with current status information

        Raises:
            ValueError: If Fabric not configured
            InstanceNotFound: If instance not found
            OperationFailed: If start fails
        """
        if not self.fabric:
            raise ValueError("Fabric provider not configured")

        try:
            result = self.fabric.start_instance(provider_ref)
            return {
                "provider_ref": result.provider_ref,
                "status": result.status.value,
                "uptime_seconds": result.uptime_seconds,
                "ip_address": result.ip_address,
            }

        except InstanceNotFound:
            raise
        except ProviderError as e:
            logger.error(f"Provider error starting instance: {e}")
            raise OperationFailed(
                operation="start_instance",
                provider_ref=provider_ref,
                reason=str(e),
            )

    def stop_instance(self, provider_ref: str) -> Dict[str, str]:
        """
        Stop an instance via Fabric.

        Args:
            provider_ref: Provider reference

        Returns:
            Dict with updated status

        Raises:
            ValueError: If Fabric not configured
            InstanceNotFound: If instance not found
            OperationFailed: If stop fails
        """
        if not self.fabric:
            raise ValueError("Fabric provider not configured")

        try:
            result = self.fabric.stop_instance(provider_ref)
            return {
                "provider_ref": result.provider_ref,
                "status": result.status.value,
                "uptime_seconds": result.uptime_seconds,
            }

        except InstanceNotFound:
            raise
        except ProviderError as e:
            logger.error(f"Provider error stopping instance: {e}")
            raise OperationFailed(
                operation="stop_instance",
                provider_ref=provider_ref,
                reason=str(e),
            )

    def reboot_instance(self, provider_ref: str) -> Dict[str, str]:
        """
        Reboot an instance via Fabric.

        Args:
            provider_ref: Provider reference

        Returns:
            Dict with updated status

        Raises:
            ValueError: If Fabric not configured
            InstanceNotFound: If instance not found
            OperationFailed: If reboot fails
        """
        if not self.fabric:
            raise ValueError("Fabric provider not configured")

        try:
            result = self.fabric.reboot_instance(provider_ref)
            return {
                "provider_ref": result.provider_ref,
                "status": result.status.value,
                "uptime_seconds": result.uptime_seconds,
            }

        except InstanceNotFound:
            raise
        except ProviderError as e:
            logger.error(f"Provider error rebooting instance: {e}")
            raise OperationFailed(
                operation="reboot_instance",
                provider_ref=provider_ref,
                reason=str(e),
            )

    def delete_instance(self, provider_ref: str) -> None:
        """
        Delete an instance via Fabric.

        Args:
            provider_ref: Provider reference

        Raises:
            ValueError: If Fabric not configured
            InstanceNotFound: If instance not found
            OperationFailed: If deletion fails
        """
        if not self.fabric:
            raise ValueError("Fabric provider not configured")

        try:
            self.fabric.delete_instance(provider_ref)
            logger.info(f"Deleted instance {provider_ref}")

        except InstanceNotFound:
            raise
        except ProviderError as e:
            logger.error(f"Provider error deleting instance: {e}")
            raise OperationFailed(
                operation="delete_instance",
                provider_ref=provider_ref,
                reason=str(e),
            )

    def get_instance_status(self, provider_ref: str) -> Dict[str, str]:
        """
        Get instance status via Fabric.

        Args:
            provider_ref: Provider reference

        Returns:
            Dict with status information

        Raises:
            ValueError: If Fabric not configured
            InstanceNotFound: If instance not found
        """
        if not self.fabric:
            raise ValueError("Fabric provider not configured")

        try:
            result = self.fabric.get_instance_status(provider_ref)
            return {
                "provider_ref": result.provider_ref,
                "status": result.status.value,
                "hostname": result.hostname,
                "memory_mb": result.memory_mb,
                "cores": result.cores,
                "disk_gb": result.disk_gb,
                "ip_address": result.ip_address,
                "uptime_seconds": result.uptime_seconds,
            }

        except InstanceNotFound:
            raise
        except ProviderError as e:
            logger.error(f"Provider error getting instance status: {e}")
            raise OperationFailed(
                operation="get_instance_status",
                provider_ref=provider_ref,
                reason=str(e),
            )

    def clone_template(self, node_id: str, template_id: str, new_name: str) -> str:
        """
        Clone a template via Fabric.

        Args:
            node_id: Target node
            template_id: Template reference
            new_name: Name for cloned instance

        Returns:
            New provider_ref

        Raises:
            ValueError: If Fabric not configured
            InstanceNotFound: If template not found
            OperationFailed: If clone fails
        """
        if not self.fabric:
            raise ValueError("Fabric provider not configured")

        try:
            return self.fabric.clone_template(node_id, template_id, new_name)

        except InstanceNotFound:
            raise
        except ProviderError as e:
            logger.error(f"Provider error cloning template: {e}")
            raise OperationFailed(
                operation="clone_template",
                provider_ref=template_id,
                reason=str(e),
            )

    def get_task_status(self, task_id: str) -> Dict[str, str]:
        """
        Get task status via Fabric.

        Args:
            task_id: Task ID returned from async operations

        Returns:
            Dict with task status information

        Raises:
            ValueError: If Fabric not configured
            ProviderError: If query fails
        """
        if not self.fabric:
            raise ValueError("Fabric provider not configured")

        try:
            result = self.fabric.get_task_status(task_id)
            return {
                "task_id": result.task_id,
                "status": result.status,
                "progress_percent": result.progress_percent,
                "exit_status": result.exit_status,
                "error_message": result.error_message,
                "started_at": result.started_at.isoformat() if result.started_at else None,
                "completed_at": result.completed_at.isoformat() if result.completed_at else None,
            }

        except ProviderError as e:
            logger.error(f"Provider error getting task status: {e}")
            raise OperationFailed(
                operation="get_task_status",
                provider_ref=task_id,
                reason=str(e),
            )


# Singleton instance
fabric_service = FabricService()
