"""Custom exception classes for microservices."""
from typing import Optional, Dict, Any


class MicroserviceException(Exception):
    """Base exception for all microservice errors."""

    def __init__(
        self,
        message: str,
        error_code: str = "INTERNAL_ERROR",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(MicroserviceException):
    """Validation error."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=400,
            details=details,
        )


class NotFoundError(MicroserviceException):
    """Resource not found error."""

    def __init__(self, message: str, resource_type: str = "Resource"):
        super().__init__(
            message=message,
            error_code="NOT_FOUND",
            status_code=404,
            details={"resource_type": resource_type},
        )


class ConflictError(MicroserviceException):
    """Resource conflict error."""

    def __init__(self, message: str):
        super().__init__(
            message=message,
            error_code="CONFLICT",
            status_code=409,
        )


class DatabaseError(MicroserviceException):
    """Database operation error."""

    def __init__(self, message: str):
        super().__init__(
            message=message,
            error_code="DATABASE_ERROR",
            status_code=500,
        )


class KafkaError(MicroserviceException):
    """Kafka operation error."""

    def __init__(self, message: str):
        super().__init__(
            message=message,
            error_code="KAFKA_ERROR",
            status_code=500,
        )


class ExternalServiceError(MicroserviceException):
    """External service call error (circuit breaker)."""

    def __init__(self, message: str, service_name: str):
        super().__init__(
            message=message,
            error_code="EXTERNAL_SERVICE_ERROR",
            status_code=503,
            details={"service_name": service_name},
        )


class IdempotencyError(MicroserviceException):
    """Idempotent operation error."""

    def __init__(self, message: str, event_id: str):
        super().__init__(
            message=message,
            error_code="IDEMPOTENCY_ERROR",
            status_code=409,
            details={"event_id": event_id},
        )
