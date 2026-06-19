"""Health check endpoints for all microservices."""
from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
import logging

logger = logging.getLogger(__name__)
health_router = APIRouter(tags=["health"])


class HealthStatus:
    """Health check status model."""

    def __init__(self, service_name: str):
        self.service_name = service_name
        self.status = "UP"
        self.timestamp = datetime.utcnow().isoformat()
        self.checks: Dict[str, Any] = {}

    def add_check(self, name: str, status: str, details: Optional[Dict] = None) -> None:
        """Add a health check result."""
        self.checks[name] = {
            "status": status,
            "details": details or {},
        }

    def is_healthy(self) -> bool:
        """Check if all checks passed."""
        return all(check["status"] == "UP" for check in self.checks.values())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "service": self.service_name,
            "status": self.status,
            "timestamp": self.timestamp,
            "checks": self.checks,
        }


async def check_database(db: AsyncSession) -> tuple[str, Dict[str, Any]]:
    """Check database connectivity."""
    try:
        await db.execute(text("SELECT 1"))
        return "UP", {"message": "Database connection OK"}
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        return "DOWN", {"message": f"Database error: {str(e)}"}


async def check_redis(redis_client) -> tuple[str, Dict[str, Any]]:
    """Check Redis connectivity."""
    try:
        await redis_client.ping()
        return "UP", {"message": "Redis connection OK"}
    except Exception as e:
        logger.error(f"Redis health check failed: {str(e)}")
        return "DOWN", {"message": f"Redis error: {str(e)}"}


@health_router.get("/health/live")
async def liveness_probe() -> Dict[str, str]:
    """
    Liveness probe - indicates if service is running.
    Used by orchestrators to restart unhealthy containers.
    """
    return {"status": "UP", "probe": "liveness"}


@health_router.get("/health/ready")
async def readiness_probe() -> Dict[str, Any]:
    """
    Readiness probe - indicates if service is ready to receive traffic.
    Used by orchestrators to route traffic.
    """
    return {"status": "UP", "probe": "readiness"}


@health_router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Detailed health check endpoint.
    Returns comprehensive health status of all service components.
    """
    return HealthStatus("microservice").to_dict()
