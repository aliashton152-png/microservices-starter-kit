"""Shared module for all microservices."""
from .config import Settings, get_settings
from .utils import (
    MicroserviceException,
    ValidationError,
    NotFoundError,
    ConflictError,
    DatabaseError,
    KafkaError,
    ExternalServiceError,
    IdempotencyError,
    setup_logging,
    StructuredLogger,
    health_router,
)
from .events import (
    BaseEvent,
    EventType,
    EventTopic,
    EventPublisher,
    EventConsumer,
    SyncEventConsumer,
)
from .models import Base, TimestampMixin

__all__ = [
    "Settings",
    "get_settings",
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
    "health_router",
    "BaseEvent",
    "EventType",
    "EventTopic",
    "EventPublisher",
    "EventConsumer",
    "SyncEventConsumer",
    "Base",
    "TimestampMixin",
]
