"""Alembic environment configuration."""
import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# this is the Alembic Config object
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here for 'autogenerate' support
from app.db.base import Base
from app.db import models  # noqa: F401

target_metadata = Base.metadata


def _resolve_database_url() -> str:
    """Resolve database URL from env or alembic config sections."""
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url:
        return env_url

    main_url = config.get_main_option("sqlalchemy.url")
    if main_url:
        return main_url

    sqlalchemy_section = config.get_section("sqlalchemy", {}) or {}
    section_url = sqlalchemy_section.get("sqlalchemy.url")
    if section_url:
        return section_url

    raise RuntimeError("No database URL configured for Alembic")


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = _resolve_database_url()
    config.set_main_option("sqlalchemy.url", url)
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    url = _resolve_database_url()
    config.set_main_option("sqlalchemy.url", url)

    section = config.get_section(config.config_ini_section, {}) or {}
    section["sqlalchemy.url"] = url

    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
