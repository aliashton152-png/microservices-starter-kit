"""Notification Service API routes."""
from typing import Annotated, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import Notification, NotificationStatus
from .deps import get_db
from shared.utils.exceptions import NotFoundError

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


# Pydantic models
class NotificationResponse(BaseModel):
    """Notification response model."""

    id: str
    user_id: str
    notification_type: str
    recipient: str
    subject: Optional[str]
    body: str
    status: str
    event_id: str
    retry_count: int
    error_message: Optional[str]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


@router.get("/users/{user_id}", response_model=List[NotificationResponse])
async def get_user_notifications(
    user_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[NotificationResponse]:
    """Get notifications for a user."""
    query = select(Notification).where(Notification.user_id == user_id)

    if status:
        query = query.where(Notification.status == status)

    query = query.offset(skip).limit(limit).order_by(Notification.created_at.desc())

    result = await db.execute(query)
    notifications = result.scalars().all()

    return [NotificationResponse(**notif.to_dict()) for notif in notifications]


@router.get("/{notification_id}", response_model=NotificationResponse)
async def get_notification(
    notification_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> NotificationResponse:
    """Get notification by ID."""
    result = await db.execute(select(Notification).where(Notification.id == notification_id))
    notification = result.scalars().first()

    if not notification:
        raise NotFoundError(f"Notification {notification_id} not found", "Notification")

    return NotificationResponse(**notification.to_dict())


@router.get("", response_model=List[NotificationResponse])
async def list_notifications(
    db: Annotated[AsyncSession, Depends(get_db)],
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[NotificationResponse]:
    """List all notifications."""
    query = select(Notification)

    if status:
        query = query.where(Notification.status == status)

    query = query.offset(skip).limit(limit).order_by(Notification.created_at.desc())

    result = await db.execute(query)
    notifications = result.scalars().all()

    return [NotificationResponse(**notif.to_dict()) for notif in notifications]


@router.get("/stats/summary", response_model=dict)
async def get_notification_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """Get notification statistics."""
    from sqlalchemy import func

    # Get counts by status
    query = select(
        Notification.status,
        func.count(Notification.id).label("count"),
    ).group_by(Notification.status)

    result = await db.execute(query)
    stats = {row[0].value: row[1] for row in result.all()}

    return {
        "summary": stats,
        "total": sum(stats.values()),
    }
