"""
Core application configuration.
"""
import os
from typing import Optional


class Settings:
    """Application settings loaded from environment variables."""

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", "postgresql://user:password@localhost/core"
    )

    # Service
    SERVICE_NAME: str = "core"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"

    # Queue / Broker
    QUEUE_URL: str = os.getenv("QUEUE_URL", "redis://localhost:6379/0")

    # Security
    SECRET_KEY: Optional[str] = os.getenv("SECRET_KEY", None)

    def __init__(self) -> None:
        """Initialize settings."""
        pass


settings = Settings()
