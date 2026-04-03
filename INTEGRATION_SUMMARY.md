## Core ↔ Pulse Integration Summary

### ✅ COMPLETE - All 4 Internal Endpoints Implemented

**Endpoints for Pulse Workers:**

1. **GET /internal/jobs/{job_id}** ✅
   - Returns: Job details including payload, status, timestamps
   - Used by: Pulse to fetch job details before execution

2. **PATCH /internal/jobs/{job_id}** ✅
   - Accepts: status, error_text
   - Auto-sets: started_at (when status=running), finished_at (when status=succeeded|failed)
   - Used by: Pulse to update job status after work

3. **GET /internal/instances/{instance_id}** ✅
   - Returns: Full instance details (vcpu, ram_mb, disk_gb, status, etc)
   - Used by: Pulse to fetch instance config before provisioning

4. **PATCH /internal/instances/{instance_id}** ✅
   - Accepts: status, provider_ref, primary_ip
   - Auto-sets: updated_at timestamp
   - Used by: Pulse to save VMID/CTID and update instance status

---

### 📋 Complete Pulse Workflow

```
1. Pulse picks up job from queue
   GET /internal/jobs/{job_id}
   ↓ Returns: instance_id, operation, payload, etc

2. Pulse fetches instance details
   GET /internal/instances/{instance_id}
   ↓ Returns: plan specs (vcpu, ram_mb, disk_gb), hostname, node_id, etc

3. Pulse marks job as running
   PATCH /internal/jobs/{job_id}
   {"status": "running"}

4. Pulse calls Fabric to provision
   fabric_client.create_vm(node_id, hostname, vcpu, ram_mb, disk_gb)
   ↓ Returns: provider_ref (VMID), status

5. Pulse updates instance with provider_ref
   PATCH /internal/instances/{instance_id}
   {"status": "running", "provider_ref": "100", "primary_ip": "10.0.0.5"}

6. Pulse marks job as succeeded
   PATCH /internal/jobs/{job_id}
   {"status": "succeeded"}

Done! User can then see instance in GET /instances with running status & provider_ref.
```

---

### 📦 Service Methods Created

**JobService (app/services/jobs.py)**
```python
- get_job(db, job_id) → Job
- update_job(db, job_id, status, error_text, started_at, finished_at) → Job
- mark_job_running(db, job_id) → Job
- mark_job_succeeded(db, job_id) → Job
- mark_job_failed(db, job_id, error_text) → Job
```

**InstanceService Updates (app/services/instances.py)**
```python
- get_instance_internal(db, instance_id) → Instance  [no ownership check]
- update_instance(db, instance_id, status, provider_ref, primary_ip) → Instance
```

---

### 🔗 Data Flow Alignment

**Job Payload Structure** (set by Core, read by Pulse):
```json
{
  "operation": "provision_instance",
  "instance_id": "550e8400-e29b-41d4-a716-446655440000",
  "account_id": "a1b2c3d4-e5f6-4a5b-9c8d-7e6f5a4b3c2d",
  "plan_id": "550e8400-e29b-41d4-a716-446655440001",
  "node_id": "550e8400-e29b-41d4-a716-446655440002",
  "hostname": "web-server-01",
  "kind": "vm"
}
```

**Fabric Request** (what Pulse sends):
```python
CreateVMRequest(
  node_id="node-01",
  hostname="web-server-01",
  memory_mb=2048,      # from plan.ram_mb
  cores=2,              # from plan.vcpu
  storage_gb=50         # from plan.disk_gb
)
```

**Fabric Response** (what Pulse gets back):
```python
CreateInstanceResult(
  provider_ref="100",   # VMID from Proxmox
  status="running",
  primary_ip="10.0.0.5"
)
```

**Instance Update** (what Pulse saves to Core):
```json
PATCH /internal/instances/{instance_id}
{
  "status": "running",
  "provider_ref": "100",
  "primary_ip": "10.0.0.5"
}
```

---

### ✅ Ready for Pulse Implementation

Pulse can now:
1. ✅ Fetch jobs with all needed context
2. ✅ Fetch instances for spec details
3. ✅ Mark jobs as running/succeeded/failed
4. ✅ Update instances with VMID + IPs

No more Core API gaps! 🚀

---

### Files Modified/Created

- ✅ `app/services/jobs.py` - Added JobService class with CRUD methods
- ✅ `app/services/instances.py` - Added get_instance_internal() & update_instance()
- ✅ `app/schemas/internal.py` - Created internal request/response models
- ✅ `app/api/routes/internal.py` - Already fully implemented (4 endpoints)
- ✅ `app/api/routes/__init__.py` - Already exports internal router
- ✅ `app/main.py` - Already includes internal router

**Status: READY FOR PULSE** ✅
