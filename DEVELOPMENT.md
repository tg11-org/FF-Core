"""
Development guide and quick reference for Core API.
"""

# START THE SERVICE
# ================
# 1. Install: pip install -r requirements.txt
# 2. Ensure DB & Redis running (docker-compose up -d)
# 3. Apply migrations: alembic upgrade head
# 4. Add some test data (see below)
# 5. Run: python -m uvicorn app.main:app --reload
# 6. Visit: http://localhost:8000/docs

# QUICK START - CREATE TEST DATA
# ==============================
# python3 -c "
# from sqlalchemy import create_engine
# from sqlalchemy.orm import sessionmaker
# from app.db.base import Base
# from app.db.models import Plan, Node
# 
# engine = create_engine('postgresql://core_user:core_password@localhost/core_db')
# Base.metadata.create_all(bind=engine)
# Session = sessionmaker(bind=engine)
# db = Session()
# 
# # Add a plan
# plan = Plan(code='starter', name='Starter', family='balanced', instance_type='vm',
#             vcpu=2, ram_mb=2048, disk_gb=50, bandwidth_tb=1.0, price_monthly=10.0, active=1)
# 
# # Add a node
# node = Node(name='node-01', provider='proxmox', role='general', status='online',
#             total_vcpu=16, total_ram_mb=32768, total_disk_gb=500)
# 
# db.add(plan)
# db.add(node)
# db.commit()
# print('Test data added successfully')
# "

# API EXAMPLES
# ============

# 1. HEALTH CHECK
# GET /health
# → {"status": "ok", "service": "core"}

# 2. USER REGISTRATION
# POST /auth/register
# {
#   "email": "user@example.com",
#   "password": "securepass123",
#   "account_name": "My Company"
# }
# ↓
# {
#   "user": {
#     "id": "550e8400-e29b-41d4-a716-446655440000",
#     "email": "user@example.com",
#     "role": "customer",
#     ...
#   },
#   "account": {
#     "id": "a1b2c3d4-e5f6-4a5b-9c8d-7e6f5a4b3c2d",
#     "name": "My Company",
#     "status": "active"
#   }
# }

# 3. USER LOGIN
# POST /auth/login
# {
#   "email": "user@example.com",
#   "password": "securepass123"
# }
# ↓
# {
#   "user": {...},
#   "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
# }

# 4. CREATE INSTANCE (requires auth token)
# POST /instances
# Authorization: Bearer <token>
# {
#   "plan_id": "550e8400-e29b-41d4-a716-446655440000",
#   "hostname": "web-server-01"
# }
# ↓
# {
#   "instance": {...},
#   "job": {...}
# }

# 5. LIST INSTANCES
# GET /instances?skip=0&limit=50
# Authorization: Bearer <token>
# ↓
# {
#   "items": [...],
#   "total": 5,
#   "offset": 0,
#   "limit": 50
# }

# 6. GET SINGLE INSTANCE
# GET /instances/{instance_id}
# Authorization: Bearer <token>
# ↓
# {...instance details...}

# 7. MANAGE INSTANCE LIFECYCLE
# POST /instances/{instance_id}/start       # Start instance
# POST /instances/{instance_id}/stop        # Stop instance
# POST /instances/{instance_id}/reboot      # Reboot instance
# DELETE /instances/{instance_id}           # Delete instance
# Authorization: Bearer <token> (all require auth)

# FILE STRUCTURE
# ==============
# app/
#   main.py                     ← FastAPI app
#   core/
#     config.py                 ← Settings
#     security.py               ← Password hashing & JWT
#   api/
#     dependencies.py           ← Auth dependencies
#     routes/
#       health.py               ← GET /health
#       auth.py                 ← POST /auth/register, /auth/login
#       instances.py            ← Instance CRUD routes
#   db/
#     base.py                   ← ORM base
#     session.py                ← DB connection
#     models.py                 ← Plan, Node, Instance, Job, User, etc
#   schemas/
#     common.py                 ← Shared schemas
#     auth.py                   ← User/auth schemas
#     instances.py              ← Instance schemas
#   services/
#     jobs.py                   ← Queue producer
#     scheduler.py              ← Node selection
#     instances.py              ← Instance logic
#     auth.py                   ← Auth logic
#     audit.py                  ← Audit logging

# KEY DESIGN PATTERNS
# ===================
# 1. Models (models.py) - ORM entities
# 2. Schemas (schemas/) - Pydantic I/O validation
# 3. Services (services/) - Business logic
# 4. Routes (routes/) - Handlers (thin, delegate to services)
# 5. Dependencies (dependencies.py) - FastAPI injection

# AUTHENTICATION
# ==============
# Use in routes:
#   def route(current_user: User = Depends(get_current_user))
#
# The get_current_user dependency:
# - Extracts Bearer token from Authorization header
# - Verifies JWT token validity
# - Fetches User from database
# - Raises 401 if invalid

# DATABASE MIGRATIONS
# ===================
# Create migration:   alembic revision --autogenerate -m "Description"
# Apply migrations:   alembic upgrade head
# Revert migration:   alembic downgrade -1
# View migration history: alembic current / alembic branches

# ADDING NEW ENDPOINTS
# ====================
# 1. Create schema in schemas/
# 2. Create service in services/
# 3. Create route handler in api/routes/
# 4. Import router in main.py
# 5. Use Depends(get_current_user) for protected routes
# 6. Create migration if adding models: alembic revision --autogenerate

# TESTING
# =======
# pytest tests/
# pytest tests/test_health.py -v

# MODELS CREATED
# ==============
# - User (email, password_hash, role, is_active)
# - Account (name, status)
# - BillingSubscription (account subscription & renewal)
# - BillingInvoice (monthly invoices for accounts)
# - Plan (compute tier: vcpu, ram, disk, price)
# - Node (hypervisor: capacity, status)
# - Instance (customer VM/container)
# - Job (async task: provision, start, stop, reboot, delete)
# - AuditEvent (compliance logging)

# SERVICES CREATED
# ================
# - AuthService: register_user, login_user, get_user_by_id
# - InstanceService: create, list, get, delete, start, stop, reboot
# - AuditService: log_event, log_instance_created, log_user_login, etc
# - SchedulerService: select_node (selects compute node for instances)
# - QueueProducerStub: enqueue_job (placeholder for Redis/RabbitMQ)

# ENVIRONMENT VARIABLES
# =====================
# DATABASE_URL: PostgreSQL connection string
# QUEUE_URL: Redis connection string
# SECRET_KEY: JWT secret (CHANGE IN PRODUCTION)
# DEBUG: Enable debug mode

# NEXT STEPS
# ==========
# - Add capacity tracking / quotas
# - Implement real queue backend (Redis/RabbitMQ)
# - Add request logging & monitoring
# - Implement console access endpoint
# - Add password reset flows
# - Add multi-factor authentication
# - Implement state sync service
# - Add comprehensive error handling

