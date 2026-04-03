## Pulse Developer Quick Reference: Using Core API

### Base URL
```
http://localhost:8000  (dev)
https://core.forge.internal  (prod)
```

### Job Fetching
```python
import httpx

# Fetch job details
async def get_job(job_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"http://localhost:8000/internal/jobs/{job_id}",
            timeout=5
        )
        if response.status_code == 404:
            # Job not found
            return None
        
        job = response.json()
        return {
            "id": job["id"],
            "instance_id": job["instance_id"],
            "type": job["type"],  # provision_instance, start_instance, etc
            "status": job["status"],
            "payload_json": job["payload_json"],  # ← Your work context!
            "created_at": job["created_at"],
            "started_at": job["started_at"],
            "finished_at": job["finished_at"],
            "error_text": job["error_text"],
        }
```

### Instance Fetching
```python
# Fetch instance specs before provisioning
async def get_instance(instance_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"http://localhost:8000/internal/instances/{instance_id}",
            timeout=5
        )
        if response.status_code == 404:
            return None
        
        instance = response.json()
        return {
            "instance_id": instance["id"],
            "account_id": instance["account_id"],
            "plan_id": instance["plan_id"],
            "node_id": instance["node_id"],
            "hostname": instance["hostname"],
            "kind": instance["kind"],  # "vm" or "ct"
            "vcpu": instance["vcpu"],
            "ram_mb": instance["ram_mb"],
            "disk_gb": instance["disk_gb"],
            "status": instance["status"],
            "provider_ref": instance["provider_ref"],  # Will be None until you set it
            "primary_ip": instance["primary_ip"],
        }
```

### Mark Job Running
```python
# Before you start work
async def mark_job_running(job_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.patch(
            f"http://localhost:8000/internal/jobs/{job_id}",
            json={"status": "running"},
            timeout=5
        )
        return response.json() if response.status_code == 200 else None
```

### Update Instance After Provisioning
```python
# After Fabric succeeds
async def update_instance(
    instance_id: str,
    status: str,
    provider_ref: str,  # VMID or CTID from Proxmox
    primary_ip: str,
):
    async with httpx.AsyncClient() as client:
        response = await client.patch(
            f"http://localhost:8000/internal/instances/{instance_id}",
            json={
                "status": status,  # "running", "stopped", etc
                "provider_ref": provider_ref,  # "100" (VMID) or "1001" (CTID)
                "primary_ip": primary_ip,  # "10.0.0.5"
            },
            timeout=5
        )
        return response.json() if response.status_code == 200 else None
```

### Mark Job Succeeded
```python
# After everything worked
async def mark_job_succeeded(job_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.patch(
            f"http://localhost:8000/internal/jobs/{job_id}",
            json={"status": "succeeded"},
            timeout=5
        )
        return response.json() if response.status_code == 200 else None
```

### Mark Job Failed
```python
# If something goes wrong
async def mark_job_failed(job_id: str, error_message: str):
    async with httpx.AsyncClient() as client:
        response = await client.patch(
            f"http://localhost:8000/internal/jobs/{job_id}",
            json={
                "status": "failed",
                "error_text": error_message,
            },
            timeout=5
        )
        return response.json() if response.status_code == 200 else None
```

---

### Typical Provision Workflow

```python
async def provision_instance_handler(job_id: str):
    """Main job handler called for each provision request."""
    
    # 1. Fetch job details
    job = await get_job(job_id)
    if not job:
        return False
    
    instance_id = job["instance_id"]
    payload = job["payload_json"]
    
    try:
        # 2. Mark job as running
        await mark_job_running(job_id)
        
        # 3. Fetch instance details for specs
        instance = await get_instance(instance_id)
        if not instance:
            raise ValueError(f"Instance {instance_id} not found")
        
        # 4. Call Fabric to create VM/container
        if instance["kind"] == "vm":
            result = await fabric_client.create_vm(
                node_id=instance["node_id"],
                hostname=instance["hostname"],
                vcpu=instance["vcpu"],
                ram_mb=instance["ram_mb"],
                disk_gb=instance["disk_gb"],
            )
        else:  # container
            result = await fabric_client.create_container(
                node_id=instance["node_id"],
                hostname=instance["hostname"],
                cores=instance["vcpu"],
                memory_mb=instance["ram_mb"],
                storage_gb=instance["disk_gb"],
            )
        
        # 5. Update instance with VMID/CTID and IP
        await update_instance(
            instance_id=instance_id,
            status="running",
            provider_ref=result.provider_ref,  # VMID or CTID
            primary_ip=result.primary_ip or "",
        )
        
        # 6. Mark job as succeeded
        await mark_job_succeeded(job_id)
        
        return True
    
    except Exception as e:
        await mark_job_failed(job_id, str(e))
        return False
```

---

### Lifecycle Workflow (Start/Stop/Reboot)

Simpler than provision - just execute lifecycle command:

```python
async def lifecycle_handler(job_id: str):
    """Handle start/stop/reboot jobs."""
    
    job = await get_job(job_id)
    if not job:
        return False
    
    instance_id = job["instance_id"]
    operation = job["type"]  # start_instance, stop_instance, reboot_instance
    
    try:
        await mark_job_running(job_id)
        
        instance = await get_instance(instance_id)
        provider_ref = instance["provider_ref"]
        
        if not provider_ref:
            raise ValueError("Instance has no provider_ref - not yet provisioned")
        
        # Call appropriate Fabric method
        if operation == "start_instance":
            result = await fabric_client.start(provider_ref)
        elif operation == "stop_instance":
            result = await fabric_client.stop(provider_ref)
        elif operation == "reboot_instance":
            result = await fabric_client.reboot(provider_ref)
        
        # Update instance status
        await update_instance(
            instance_id=instance_id,
            status=result.status,  # "running", "stopped", etc
        )
        
        await mark_job_succeeded(job_id)
        return True
    
    except Exception as e:
        await mark_job_failed(job_id, str(e))
        return False
```

---

### Error Handling Tips

1. **404 on job/instance** → Job was deleted or invalid ID
   - SAFE to ignore, mark as error

2. **500 from Core** → Bug in Core, report it
   - RETRY carefully, or escalate

3. **Timeout on job fetch** → Network or Core is slow
   - RETRY with backoff

4. **Fabric error during provisioning** → Infrastructure problem
   - CATCH exception, mark job as failed with error message
   - Core will show user: "Instance failed to create: <error_message>"

---

### Status Values Reference

**Job Statuses** (set by Pulse):
- `queued` ← Initial state (from Core)
- `running` ← Set when you start work
- `succeeded` ← Set when done
- `failed` ← Set if error
- `retrying` ← (future)

**Instance Statuses** (set by Pulse):
- `provisioning` ← Initial state (from Core)
- `running` ← After provision/start succeeds
- `stopped` ← After stop succeeds
- `suspended` ← (billing related, set by Core)
- `deleting` ← When delete job is running
- `deleted` ← When delete completes
- `failed` ← On error

---

### Constants & Reference

**Job Types** (from job["type"]):
```
provision_instance
start_instance
stop_instance
reboot_instance
delete_instance
resize_instance
sync_state
backup_instance
```

**Instance Kinds** (from instance["kind"]):
```
vm         ← QEMU KVM virtual machine
ct         ← LXC container
vpn        ← VPN appliance (future)
storage    ← Storage node (future)
```

---

### Debugging

**Test if Core API is working:**
```bash
curl http://localhost:8000/health
# Should return: {"status":"ok","service":"core"}
```

**Test internal endpoint:**
```bash
curl http://localhost:8000/internal/jobs/invalid-id
# Should return 404 (endpoint exists but job not found)
```

**Check database directly:**
```bash
psql -U core_user -d core_db -c "SELECT id, type, status FROM jobs LIMIT 5;"
```

---

**Ready to build! 🚀 Questions? Check INTEGRATION_SUMMARY.md or PULSE_INTEGRATION_CHECKLIST.md**
