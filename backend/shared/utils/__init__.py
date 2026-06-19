"""Shared utilities for microservices."""
from .exceptions import (
    MicroserviceException,
    ValidationError,
    NotFoundError,
    ConflictError,
    DatabaseError,
    KafkaError,
    ExternalServiceError,
    IdempotencyError,
)
from .logging import setup_logging, StructuredLogger, JSONFormatter
from .health import health_router, HealthStatus, check_database, check_redis

__all__ = [
    "MicroserviceException",
    "ValidationError",
    "NotFoundError",
    "ConflictError",
    "DatabaseError",
    "KafkaError",
    "ExternalServiceError",
    "IdempotencyError",
    "setup_logging",
    "StructuredLogger",
    "JSONFormatter",
    "health_router",
    "HealthStatus",
    "check_database",
    "check_redis",
]
