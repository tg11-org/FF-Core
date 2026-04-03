"""
Base model for all SQLAlchemy ORM models.
"""
from sqlalchemy.orm import declarative_base, DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all ORM models."""

    pass


# Re-export for convenience
__all__ = ["Base"]
