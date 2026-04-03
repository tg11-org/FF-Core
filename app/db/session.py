"""
Database session management.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session as SQLAlchemySession

from app.core.config import settings


class DatabaseEngine:
    """Manages database connection and session creation."""

    def __init__(self) -> None:
        """Initialize database engine."""
        self.engine = create_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
            echo=settings.DEBUG,
        )
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )

    def get_session(self) -> SQLAlchemySession:
        """Get a new database session."""
        return self.SessionLocal()

    def close_all(self) -> None:
        """Close all connections."""
        self.engine.dispose()


# Global database engine instance
db_engine = DatabaseEngine()


def get_db() -> SQLAlchemySession:
    """
    Dependency for getting a database session.
    Use with FastAPI Depends() in route handlers.
    """
    db = db_engine.get_session()
    try:
        yield db
    finally:
        db.close()
