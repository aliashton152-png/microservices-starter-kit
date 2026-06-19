"""Notification Service configuration."""
from shared.config import Settings


class NotificationServiceSettings(Settings):
    """Notification Service specific settings."""

    SERVICE_NAME: str = "notification-service"
    SERVICE_PORT: int = 8003
    DATABASE_URL: str = "sqlite:///./notification_service.db"
    KAFKA_GROUP_ID: str = "notification-service-group"
