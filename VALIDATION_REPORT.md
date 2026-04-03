## Core Validation Report

### Status: 🟡 PARTIAL ALIGNMENT - GAPS FOUND

---

## 1. Core ↔ Pulse Interface ✅ GOOD

**Pulse expects from Core:**
- `GET /internal/jobs/{job_id}` ← **MISSING** - Need internal API endpoint
- `GET /internal/instances/{instance_id}` ← **MISSING** - Need internal API endpoint
- `PATCH /internal/jobs/{job_id}` ← **MISSING** - Need to update job status
- `PATCH /internal/instances/{instance_id}` ← **MISSING** - Need to update instance status

**Job payload format (what Pulse expects):**
```
payload_json: {
  "instance_id": str,
  "plan_id": str,
  "node_id": str,
  "hostname": str
}
```
✅ Core creates this correctly in `enqueue_provision_job()`

---

## 2. Core Models ↔ Fabric Models ✅ ALIGNED

**Instance Status Enums:**

Core:
```python
InstanceStatus: provisioning, running, stopped, suspended, deleting, deleted, failed
```

Fabric:
```python
InstanceStatus: running, stopped, paused, provisioning, error, unknown
```

⚠️ **ACTION**: Core should use Fabric's InstanceStatus where possible. Add mapping:
- Core `suspended` → Fabric `stopped`
- Core `deleted` → Fabric `stopped` (infrastructure-wise)
- Core `failed` → Fabric `error`

**Instance Kind Enums:**

Core: `vm`, `ct`, `vpn`, `storage`
Fabric: `container`, `vm`

✅ Core `vm` ↔ Fabric `vm`, Core `ct` ↔ Fabric `container`

---

## 3. Instance Models ✅ FIELDS ALIGNED

**Fabric Request Models expect:**
```
CreateVMRequest: node_id, hostname, memory_mb, cores, storage_gb, template_id
CreateContainerRequest: node_id, hostname, memory_mb, cores, storage_gb, template_id, password, ssh_key
```

**Core Instance has:**
- ✅ node_id
- ✅ hostname
- ✅ vcpu (maps to cores)
- ✅ ram_mb (maps to memory_mb)
- ✅ disk_gb (maps to storage_gb)
- ✅ kind (vm vs ct)
- ✅ plan_id (contains defaults)
- ⚠️ MISSING: template_id, password, ssh_key (stored in plan? or Job payload?)

---

## 4. Job Lifecycle ⚠️ NEEDS IMPLEMENTATION

**What exists in Core:**
- ✅ Job model with status: queued, provisioning, running, succeeded, failed, retrying
- ✅ enqueue_job() stub in QueueProducerStub
- ✅ Instance → Job creation in create_instance()

**What Pulse needs:**
- ✅ GET job details
- ✅ Update job status and error_text on completion
- ✅ Update instance status and provider_ref after provisioning

**Missing in Core:**
1. `POST /internal/jobs/{job_id}/started` - Mark job as running
2. `POST /internal/jobs/{job_id}/succeeded` - Mark job as succeeded
3. `POST /internal/jobs/{job_id}/failed` - Mark job as failed with error
4. `PATCH /internal/instances/{instance_id}` - Update instance status, provider_ref, primary_ip

---

## 5. Fabric Integration Points

**What's imported:**
- ✅ Core `requirements.txt` has `-e ../Fabric` (local package import)
- ✅ Fabric exports models: CreateContainerRequest, CreateVMRequest, CreateInstanceResult
- ✅ FabricProvider abstract base class defined

**What needs to happen in Pulse:**
1. Pulse pulls job from queue
2. Pulse calls `core_client.get_job(job_id)`
3. Pulse calls `fabric_client.create_container()` or `fabric_client.create_vm()`
4. Pulse calls `core_client.update_instance()` with provider_ref
5. Pulse marks job as succeeded/failed

---

## 6. Forge (Django) ⚠️ OUT OF SCOPE FOR NOW

**Status:** Separate Django app, communicates with Core via HTTPS/JSON API
**Integration later:** Forge will call Core endpoints with auth token

---

## Required Changes (Priority Order)

### HIGH - Core API Endpoints (Must implement)
1. **Internal API for Pulse:**
   - `GET /internal/jobs/{job_id}` - Fetch job detail
   - `GET /internal/instances/{instance_id}` - Fetch instance detail
   - `PATCH /internal/jobs/{job_id}` - Update job (status, error_text, started_at, finished_at)
   - `PATCH /internal/instances/{instance_id}` - Update instance (status, provider_ref, primary_ip)

2. **User-facing endpoints:**
   - Verify all 8 routes work with auth (already created, just needs testing)

### MEDIUM - Data Alignment
1. Add template_id, password, ssh_key to Instance model or Job payload
2. Ensure InstanceStatus enum values align with Fabric
3. Map Core job_type names to Pulse expectations

### LOW - Documentation
1. Document job payload schema
2. Document internal API contract
3. Create integration test suite

---

## Files to Create/Modify

### Create:
- [ ] `app/api/routes/internal.py` - Internal endpoints for Pulse
- [ ] Tests for internal API

### Modify:
- [ ] `app/db/models.py` - Add template_id, password, ssh_key fields or handle in Job
- [ ] `app/services/instances.py` - Ensure payload includes all Fabric needs
- [ ] Consider: Create shared Pydantic models that both Core and Pulse import

---

## Summary

**✅ Strengths:**
- Models align well with Fabric
- Auth/user management complete
- Job queuing structure in place
- Fabric package imported successfully

**⚠️ Gaps:**
- Pulse-facing internal API NOT implemented
- Job status update endpoints missing
- Instance update endpoint missing
- Some optional fields not yet modeled

**🎯 Next Step:** 
Implement internal API endpoints so Pulse can fetch jobs, get instance details, and update statuses after operations complete.
