"""Shared configuration for all microservices."""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Base settings for all services."""

    # Service Configuration
    SERVICE_NAME: str = "microservice"
    SERVICE_PORT: int = 8000
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = ENVIRONMENT == "development"

    # Database
    DATABASE_URL: str = "postgresql://postgres:password@postgres:5432/microservice_db"

    @property
    def async_database_url(self) -> str:
        """Return DATABASE_URL with an async SQLAlchemy driver."""
        url = self.DATABASE_URL
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        if url.startswith("sqlite:///"):
            return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
        return url

    def get_async_engine_kwargs(self) -> dict:
        """Return create_async_engine kwargs for the configured database."""
        kwargs = {
            "echo": self.DEBUG,
            "pool_recycle": self.DATABASE_POOL_RECYCLE,
        }
        if self.DATABASE_URL.startswith("postgresql"):
            kwargs.update(
                {
                    "pool_size": self.DATABASE_POOL_SIZE,
                    "max_overflow": self.DATABASE_MAX_OVERFLOW,
                    "connect_args": {"timeout": 30},
                }
            )
        return kwargs
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_POOL_RECYCLE: int = 3600

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:9092"
    KAFKA_GROUP_ID: str = "microservice-group"
    KAFKA_AUTO_OFFSET_RESET: str = "earliest"
    KAFKA_SESSION_TIMEOUT_MS: int = 30000

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    REDIS_CACHE_TTL: int = 3600

    # Celery (for Notification Service)
    CELERY_BROKER_URL: str = "redis://redis:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/2"
    CELERY_TASK_SERIALIZER: str = "json"
    CELERY_ACCEPT_CONTENT: list = ["json"]
    CELERY_RESULT_SERIALIZER: str = "json"
    CELERY_TIMEZONE: str = "UTC"
    CELERY_TASK_TRACK_STARTED: bool = True
    CELERY_TASK_TIME_LIMIT: int = 30 * 60  # 30 minutes
    CELERY_TASK_SOFT_TIME_LIMIT: int = 25 * 60  # 25 minutes

    # Notification (Email)
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@microservices.local"

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
