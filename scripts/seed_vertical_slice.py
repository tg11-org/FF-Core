"""Seed minimum Core data for local Forge -> Core -> Pulse vertical-slice testing."""

import sys
import os
import warnings

# Suppress bcrypt warnings on Windows (benign version-reading issue)
# Close stderr temporarily to suppress bcrypt's direct stderr output
warnings.filterwarnings("ignore", category=RuntimeWarning, module="bcrypt")

old_stderr = sys.stderr
try:
    # Redirect stderr to devnull during imports that might trigger bcrypt
    from io import StringIO
    devnull = StringIO()
    sys.stderr = devnull
    
    from uuid import uuid4
    from app.core.security import create_access_token, hash_password
    from app.db.models import Account, Node, Plan, User
    from app.db.session import db_engine
finally:
    sys.stderr = old_stderr


def main() -> None:
    session = db_engine.get_session()
    try:
        plan = session.query(Plan).filter(Plan.code == "local-vm-2c2g").first()
        if not plan:
            plan = Plan(
                code="local-vm-2c2g",
                name="Local VM 2c2g",
                family="balanced",
                instance_type="vm",
                vcpu=2,
                ram_mb=2048,
                disk_gb=30,
                bandwidth_tb=1.0,
                price_monthly=9.99,
                active=1,
            )
            session.add(plan)
            session.flush()

        node = session.query(Node).filter(Node.name == "node-local-1").first()
        if not node:
            node = Node(
                name="node-local-1",
                provider="proxmox",
                role="general",
                status="online",
                total_vcpu=64,
                total_ram_mb=131072,
                total_disk_gb=2000,
                reserved_vcpu=0,
                reserved_ram_mb=0,
                reserved_disk_gb=0,
            )
            session.add(node)
            session.flush()

        user = session.query(User).filter(User.email == "local-admin@forge.test").first()
        if not user:
            account = session.query(Account).filter(Account.name == "Local Test Account").first()
            if not account:
                account = Account(name="Local Test Account", status="active")
                session.add(account)
                session.flush()

            user = User(
                account_id=account.id,
                email="local-admin@forge.test",
                password_hash=hash_password("testpassword123"),
                role="customer",
                is_active=True,
            )
            session.add(user)
            session.flush()

        session.commit()

        token = create_access_token(str(user.id))
        print("SEED_COMPLETE")
        print(f"PLAN_ID={plan.id}")
        print(f"NODE_ID={node.id}")
        print(f"USER_EMAIL={user.email}")
        print("USER_PASSWORD=testpassword123")
        print(f"CORE_API_BEARER_TOKEN={token}")
    finally:
        session.close()


if __name__ == "__main__":
    main()
