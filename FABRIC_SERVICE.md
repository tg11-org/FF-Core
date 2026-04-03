# FabricService Integration Layer

## Overview

`app/services/fabric.py` provides Core with a clean service interface to the Fabric infrastructure abstraction layer. It handles provider initialization, credential management, and error mapping.

## Architecture

```
Core Instance Operations
         ↓
   InstanceService (app/services/instances.py)
         ↓
   FabricService (app/services/fabric.py) ← YOU ARE HERE
         ↓
   ProxmoxFabric (fabric/providers/proxmox.py)
         ↓
   Proxmox REST API
```

## Features

### Singleton Pattern
- Single instance of FabricService across the application
- Reuses Fabric provider connections
- Efficient resource management

### Configuration Management
- Initialize from environment variables (`PROXMOX_URL`, `PROXMOX_API_TOKEN`)
- Runtime configuration via `FabricService.configure_proxmox()`
- SSL verification and timeout configuration

### Error Mapping
- `ProviderError` → `OperationFailed` with meaningful context
- `InstanceNotFound` propagated as-is for specific handling
- All operations validate Fabric availability before execution

### All Fabric Operations Wrapped
- Container/VM creation
- Instance lifecycle (start, stop, reboot)
- Instance deletion
- Status queries
- Template cloning
- Async task monitoring

## Usage Examples

### Basic Configuration
```python
from app.services.fabric import fabric_service

# Configure at startup (in main.py or startup event)
fabric_service.configure_proxmox(
    proxmox_url="https://pve.example.com:8006",
    api_token="user@realm!tokenid=abc123",
    verify_ssl=True,
    timeout_seconds=30,
)
```

### Creating an Instance
```python
try:
    result = fabric_service.create_container(
        node_id="pve-node-1",
        hostname="web-server-1",
        memory_mb=2048,
        cores=4,
        storage_gb=50,
        password="secure_password",
        template_id="debian-11",
    )
    
    # Returns dict with:
    # {
    #   "provider_ref": "lxc:pve-node-1:100",
    #   "node_id": "pve-node-1",
    #   "kind": "container",
    #   "status": "provisioning",
    #   "created_at": "2025-04-03T12:34:56..."
    # }
    
except ValueError as e:
    # Fabric not configured
    logger.error(f"Service not ready: {e}")
except OperationFailed as e:
    # Provider error occurred
    logger.error(f"Creation failed: {e.reason}")
```

### Managing Instance Lifecycle
```python
# Start instance
status = fabric_service.start_instance("lxc:pve-node-1:100")

# Stop instance
status = fabric_service.stop_instance("lxc:pve-node-1:100")

# Reboot instance
status = fabric_service.reboot_instance("lxc:pve-node-1:100")

# Check status
status = fabric_service.get_instance_status("lxc:pve-node-1:100")
# {
#   "provider_ref": "lxc:pve-node-1:100",
#   "status": "running",
#   "hostname": "web-server-1",
#   "memory_mb": 2048,
#   "cores": 4,
#   "disk_gb": 50,
#   "ip_address": "192.168.1.100",
#   "uptime_seconds": 3600,
# }

# Delete instance
fabric_service.delete_instance("lxc:pve-node-1:100")
```

### Cloning Templates
```python
new_ref = fabric_service.clone_template(
    node_id="pve-node-1",
    template_id="debian-11",
    new_name="web-server-2",
)
# Returns: "lxc:pve-node-1:101"
```

### Monitoring Tasks
```python
task_status = fabric_service.get_task_status("UPID:pve-node-1:1234:abc123")
# {
#   "task_id": "UPID:pve-node-1:1234:abc123",
#   "status": "running",
#   "progress_percent": 75,
#   "exit_status": None,
#   "error_message": None,
#   "started_at": "2025-04-03T12:34:56...",
#   "completed_at": None,
# }
```

## Error Handling

### Configuration Missing
```python
if not fabric_service.is_configured():
    raise ValueError("Fabric provider not configured")
```

### Instance Not Found
```python
try:
    fabric_service.start_instance("lxc:bad-node:999")
except InstanceNotFound:
    logger.warning("Instance does not exist")
```

### Provider Operation Failed
```python
try:
    fabric_service.create_container(...)
except OperationFailed as e:
    logger.error(f"Operation {e.operation} failed: {e.reason}")
    logger.error(f"Provider code: {e.provider_code}")
```

## Testing

The service includes 30 comprehensive unit tests covering:
- Initialization and configuration (5 tests)
- Container creation (4 tests)
- VM creation (2 tests)
- Instance lifecycle operations (5 tests)
- Instance deletion (3 tests)
- Status queries and tasks (4 tests)
- Template cloning (3 tests)
- Error consistency (4 tests)

Run tests:
```bash
pytest tests/test_fabric_service.py -v
```

## Integration Points

FabricService should be used by:

1. **InstanceService** (`app/services/instances.py`)
   - When creating new instances
   - When managing instance lifecycle in jobs

2. **Pulse Workers** (`pulse/jobs/`)
   - When executing provision/start/stop/delete jobs
   - When monitoring task progress

3. **REST API Endpoints** (`app/api/routes/instances.py`)
   - For instance management operations
   - For status queries and monitoring

## Provider Reference Format

All operations use `provider_ref` to identify instances:
- Format: `{kind}:{node_id}:{vm_id}`
- Example: `lxc:pve-node-1:100` (container)
- Example: `qemu:pve-node-2:200` (VM)

This opaque format decouples Core from Proxmox implementation details.
