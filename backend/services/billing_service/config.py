"""Billing Service configuration."""
from shared.config import Settings


class BillingServiceSettings(Settings):
    """Billing Service specific settings."""

    SERVICE_NAME: str = "billing-service"
    SERVICE_PORT: int = 8002
    DATABASE_URL: str = "sqlite:///./billing_service.db"
    KAFKA_GROUP_ID: str = "billing-service-group"
