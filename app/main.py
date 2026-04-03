"""
Core FastAPI application entry point.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.routes import health, auth, instances, internal
from app.db import models  # noqa: F401 - Ensure models are imported for migration

# Create FastAPI app
app = FastAPI(
    title=settings.SERVICE_NAME,
    description="Forge Foundation Control Plane / Core API",
    version="0.1.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(instances.router)
app.include_router(internal.router)


@app.get("/")
def root() -> dict[str, str]:
    """Root endpoint."""
    return {"service": settings.SERVICE_NAME}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
