"""User Service configuration."""
from shared.config import Settings


class UserServiceSettings(Settings):
    """User Service specific settings."""

    SERVICE_NAME: str = "user-service"
    SERVICE_PORT: int = 8001
    DATABASE_URL: str = "sqlite:///./user_service.db"
    KAFKA_GROUP_ID: str = "user-service-group"
