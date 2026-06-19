"""User Service database models."""
from sqlalchemy import Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base
from shared.models import Base, TimestampMixin

__all__ = ["User"]


class User(Base, TimestampMixin):
    """User model."""

    __tablename__ = "users"

    id = Column(String(36), primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Integer, default=1, nullable=False)  # SQLite uses 0/1 for boolean

    def to_dict(self):
        """Convert to dictionary."""
        return {
            "id": self.id,
            "email": self.email,
            "name": self.name,
            "is_active": bool(self.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
