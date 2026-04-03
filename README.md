# Core: Forge Foundation Control Plane / API Layer

The **Core** service is the business logic and control plane for the Forge Foundation platform. It handles authentication, instance management, billing state, capacity planning, and job orchestration.

## Architecture Overview

```
Forge (Frontend)
    ↓ JSON API
    ↓
Core (This service)
    ├→ Decision making
    ├→ Validation
    ├→ Job enqueueing
    └→ State management
    ↓ Jobs
    ↓
Pulse (Worker)
    ↓
Fabric (Proxmox adapter)
    ↓
Proxmox (Compute infrastructure)
```

Core is the **source of truth** for business state: users, plans, instances, billing, and audit logs.

## Project Structure

```
Core/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app entry point
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py            # Settings (env vars)
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health.py        # Health check endpoints
│   │       └── instances.py     # Instance management endpoints
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py              # SQLAlchemy DeclarativeBase
│   │   ├── session.py           # DB connection and session management
│   │   └── models.py            # ORM models: Plan, Node, Instance, Job
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py            # Shared Pydantic schemas
│   │   └── instances.py         # Instance-specific schemas
│   │
│   └── services/
│       ├── __init__.py
│       ├── jobs.py              # Queue producer and job enqueueing
│       ├── scheduler.py         # Node selection and capacity planning
│       └── instances.py         # Instance business logic
│
├── requirements.txt             # Python dependencies
├── .env.example                 # Example environment variables
└── README.md                    # This file

```

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set up environment variables

```bash
cp .env.example .env
# Edit .env with your database and queue credentials
```

Example `.env`:
```
DATABASE_URL=postgresql://core_user:core_password@localhost/core_db
QUEUE_URL=redis://localhost:6379/0
DEBUG=False
```

### 3. Create database

```bash
# Using psql
psql -U postgres
CREATE DATABASE core_db;
CREATE USER core_user WITH PASSWORD 'core_password';
ALTER ROLE core_user SET client_encoding TO 'utf8';
ALTER ROLE core_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE core_user SET default_transaction_deferrable TO on;
ALTER ROLE core_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE core_db TO core_user;
```

### 4. Create database tables (migrations coming soon)

For now, export and import the models:

```python
from app.db.session import db_engine
from app.db.base import Base

Base.metadata.create_all(bind=db_engine.engine)
```

Or use Alembic (recommended for production):

```bash
alembic init alembic
alembic revision --autogenerate -m "Initial migration"
alembic upgrade head
```

## Running the Service

### Development mode

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production mode

```bash
gunicorn app.main:app -w 4 -b 0.0.0.0:8000
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Health Check

```bash
GET /health
```

Response:
```json
{
  "status": "ok",
  "service": "core"
}
```

### Create Instance

```bash
POST /instances
Content-Type: application/json

{
  "plan_id": "550e8400-e29b-41d4-a716-446655440000",
  "hostname": "web-server-01"
}
```

Response:
```json
{
  "instance": {
    "id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
    "account_id": "00000000-0000-0000-0000-000000000000",
    "plan_id": "550e8400-e29b-41d4-a716-446655440000",
    "node_id": "a1b2c3d4-e5f6-4a5b-9c8d-7e6f5a4b3c2d",
    "provider_ref": null,
    "kind": "vm",
    "hostname": "web-server-01",
    "status": "provisioning",
    "primary_ip": null,
    "vcpu": 4,
    "ram_mb": 8192,
    "disk_gb": 100,
    "created_at": "2026-04-03T12:34:56.789123",
    "updated_at": "2026-04-03T12:34:56.789123"
  },
  "job": {
    "id": "b1c2d3e4-f5a6-47b8-9c0d-1e2f3a4b5c6d",
    "instance_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
    "type": "provision_instance",
    "status": "queued",
    "created_at": "2026-04-03T12:34:56.789123",
    "started_at": null,
    "finished_at": null
  }
}
```

## Key Design Principles

1. **Thin Handlers**: Route handlers validate and delegate to services.
2. **Service Layer**: Business logic lives in `app/services/`.
3. **Database First**: Core is the source of truth for state.
4. **Job Queuing**: Long-running operations are enqueued, not executed directly.
5. **Explicit Types**: All functions have type hints.
6. **Statuses**: Use explicit status enums for instances and jobs.

## Next Steps

- [ ] Implement Alembic migrations
- [ ] Add authentication / session management
- [ ] Implement account / user models
- [ ] Add billing models and logic
- [ ] Add audit event logging
- [ ] Implement node capacity tracking
- [ ] Add quota/limits enforcement
- [ ] Implement console access endpoint
- [ ] Add support for multiple instance kinds (VPN, storage, etc.)
- [ ] Implement state sync service
- [ ] Add comprehensive error handling
- [ ] Add request logging and monitoring

## Development Commands

```bash
# Format code
black app/

# Lint
pylint app/

# Type check
mypy app/

# Run tests
pytest tests/

# Create initial migration
alembic revision --autogenerate -m "Initial schema"

# Apply migrations
alembic upgrade head
```

## Related Services

- **Forge**: Frontend / Dashboard
- **Pulse**: Async job worker
- **Fabric**: Proxmox abstraction layer
- **Proxmox**: Hypervisor infrastructure

See `CORE_PLAN.MD` for full platform architecture.
