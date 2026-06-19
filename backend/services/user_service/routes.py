"""User Service API routes."""
import uuid
import hashlib
from typing import Annotated, Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import User
from .deps import get_db, get_publisher
from .events import publish_user_created, publish_user_updated, publish_user_deleted
from shared import EventPublisher
from shared.utils.exceptions import ValidationError, NotFoundError, ConflictError

router = APIRouter(prefix="/api/v1/users", tags=["users"])


# Pydantic models
class UserCreate(BaseModel):
    """User creation request."""

    email: EmailStr
    name: str
    password: str


class UserUpdate(BaseModel):
    """User update request."""

    email: Optional[EmailStr] = None
    name: Optional[str] = None
    password: Optional[str] = None


class UserResponse(BaseModel):
    """User response model."""

    id: str
    email: str
    name: str
    is_active: bool
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


def hash_password(password: str) -> str:
    """Hash password using SHA256."""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against hash."""
    return hash_password(password) == password_hash


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    publisher: Annotated[EventPublisher, Depends(get_publisher)],
) -> UserResponse:
    """Create a new user."""
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    existing_user = result.scalars().first()
    if existing_user:
        raise ConflictError(f"User with email {user_data.email} already exists")

    # Validate password
    if len(user_data.password) < 8:
        raise ValidationError("Password must be at least 8 characters long")

    # Create user
    user = User(
        id=str(uuid.uuid4()),
        email=user_data.email,
        name=user_data.name,
        password_hash=hash_password(user_data.password),
        is_active=1,
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Publish event
    await publish_user_created(publisher, user)

    return UserResponse(**user.to_dict())


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str, db: Annotated[AsyncSession, Depends(get_db)]
) -> UserResponse:
    """Get user by ID."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise NotFoundError(f"User {user_id} not found", "User")
    return UserResponse(**user.to_dict())


@router.get("", response_model=List[UserResponse])
async def list_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = 0,
    limit: int = 100,
) -> List[UserResponse]:
    """List all users."""
    result = await db.execute(select(User).offset(skip).limit(limit))
    users = result.scalars().all()
    return [UserResponse(**user.to_dict()) for user in users]


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_data: UserUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    publisher: Annotated[EventPublisher, Depends(get_publisher)],
) -> UserResponse:
    """Update user by ID."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise NotFoundError(f"User {user_id} not found", "User")

    # Check email uniqueness if updating email
    if user_data.email and user_data.email != user.email:
        result = await db.execute(select(User).where(User.email == user_data.email))
        if result.scalars().first():
            raise ConflictError(f"Email {user_data.email} already in use")
        user.email = user_data.email

    if user_data.name:
        user.name = user_data.name

    if user_data.password:
        if len(user_data.password) < 8:
            raise ValidationError("Password must be at least 8 characters")
        user.password_hash = hash_password(user_data.password)

    await db.commit()
    await db.refresh(user)

    # Publish event
    await publish_user_updated(publisher, user)

    return UserResponse(**user.to_dict())


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    publisher: Annotated[EventPublisher, Depends(get_publisher)],
) -> None:
    """Delete user by ID."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise NotFoundError(f"User {user_id} not found", "User")

    await db.delete(user)
    await db.commit()

    # Publish event
    await publish_user_deleted(publisher, user_id)
