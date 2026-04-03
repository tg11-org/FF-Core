# Job Scheduler Architecture (Core -> Pulse -> Fabric)

## Goal
Provide a consistent, queue-driven execution model for all infrastructure operations while keeping Core stateless and Pulse responsible for provider side effects.

## Flow
1. Core API receives request (create/start/stop/reboot/delete).
2. Core validates account ownership, plan/node eligibility, and input constraints.
3. Core creates `instances` and/or `jobs` DB rows in one transaction.
4. Core enqueues a normalized operation payload to the queue broker.
5. Pulse worker dequeues job, executes Fabric provider method, updates job/instance state.
6. Core API serves status via `jobs` and `instances` resources.

## Queue Contract
All queued instance operations use the same payload shape:

```json
{
  "operation": "provision_instance",
  "instance_id": "uuid",
  "account_id": "uuid",
  "provider_ref": "optional",
  "plan_id": "optional",
  "node_id": "optional",
  "hostname": "optional",
  "kind": "optional"
}
```

Required fields by operation:
- `provision_instance`: `instance_id`, `plan_id`, `node_id`, `hostname`
- `start_instance`: `instance_id`, `provider_ref`
- `stop_instance`: `instance_id`, `provider_ref`
- `reboot_instance`: `instance_id`, `provider_ref`
- `delete_instance`: `instance_id`, `provider_ref`

## Priority Policy
- Priority 1: `provision_instance`, `delete_instance`
- Priority 2: `start_instance`, `stop_instance`, `reboot_instance`
- Priority 3+: maintenance operations (`resize`, `sync`, `backup`)

## Scheduling Policy
Node selection uses a best-fit score with capacity checks:
- Hard constraints:
  - `available_vcpu >= plan.vcpu`
  - `available_ram_mb >= plan.ram_mb`
  - `available_disk_gb >= plan.disk_gb`
- Role affinity (plan family -> preferred roles):
  - `hr` -> `highram`, fallback `general`
  - `hc` -> `highcpu`, fallback `general`
  - `storage` -> `storage`, fallback `general`
  - default -> `general` then specialized nodes
- Scoring (lower is better):
  - `0.45 * cpu_util + 0.35 * ram_util + 0.20 * disk_util`

## Failure Semantics
- Queue enqueue failure should mark job as `failed` (future enhancement if queue backend returns explicit errors).
- Worker retries should transition jobs through `retrying` with bounded attempts.
- Provider errors should be captured into `jobs.error_text` and reflected in instance status.

## Ownership and Idempotency
- Core enforces account ownership before enqueuing lifecycle jobs.
- Hostname uniqueness per account is enforced in service layer.
- Workers should treat duplicate deliveries as idempotent based on `job_id`.

## Implementation Notes
- Core helpers:
  - `build_instance_job_payload(...)`
  - `enqueue_instance_operation(...)`
- Legacy helper `enqueue_provision_job(...)` now delegates to the shared path for compatibility.
