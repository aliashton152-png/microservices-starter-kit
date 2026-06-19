"""Notification Service database models."""
from sqlalchemy import Column, String, Integer, Enum as SQLEnum
from enum import Enum
from shared.models import Base, TimestampMixin

__all__ = ["Notification", "NotificationStatus", "NotificationType"]


class NotificationType(str, Enum):
    """Notification type enumeration."""

    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"


class NotificationStatus(str, Enum):
    """Notification status enumeration."""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    BOUNCED = "bounced"


class Notification(Base, TimestampMixin):
    """Notification model."""

    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, index=True)
    user_id = Column(String(36), index=True, nullable=False)
    notification_type = Column(SQLEnum(NotificationType), nullable=False)
    recipient = Column(String(255), nullable=False)
    subject = Column(String(255), nullable=True)
    body = Column(String(2000), nullable=False)
    status = Column(SQLEnum(NotificationStatus), default=NotificationStatus.PENDING, nullable=False)
    event_id = Column(String(36), index=True, nullable=False)
    retry_count = Column(Integer, default=0, nullable=False)
    error_message = Column(String(1000), nullable=True)

    def to_dict(self):
        """Convert to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "notification_type": self.notification_type.value,
            "recipient": self.recipient,
            "subject": self.subject,
            "body": self.body,
            "status": self.status.value,
            "event_id": self.event_id,
            "retry_count": self.retry_count,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
