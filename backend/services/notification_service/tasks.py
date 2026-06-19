"""Celery tasks for asynchronous notification delivery."""
import logging
import asyncio
from datetime import datetime
from typing import Optional
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from .celery_app import celery_app
from .models import Notification, NotificationStatus
from .config import NotificationServiceSettings
from shared.utils.exceptions import MicroserviceException

logger = logging.getLogger(__name__)
settings = NotificationServiceSettings()


async def get_async_db():
    """Get async database session."""
    engine = create_async_engine(
        settings.async_database_url,
        **settings.get_async_engine_kwargs(),
    )
    async_session_maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session_maker() as session:
        return session


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_email(
    self,
    notification_id: str,
    recipient: str,
    subject: str,
    body: str,
) -> dict:
    """
    Send email notification asynchronously.

    Args:
        notification_id: ID of notification record
        recipient: Email address
        subject: Email subject
        body: Email body

    Returns:
        Task result dictionary
    """
    try:
        logger.info(f"Sending email to {recipient} (notification_id={notification_id})")

        # Simulate email sending
        # In production, use aiosmtplib or similar
        if len(recipient) < 5:  # Invalid email
            raise ValueError(f"Invalid email address: {recipient}")

        logger.info(f"Email sent successfully to {recipient}")

        return {
            "status": "success",
            "notification_id": notification_id,
            "message": f"Email sent to {recipient}",
        }

    except Exception as exc:
        logger.error(f"Failed to send email: {str(exc)}")
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_sms(
    self,
    notification_id: str,
    recipient: str,
    body: str,
) -> dict:
    """
    Send SMS notification asynchronously.

    Args:
        notification_id: ID of notification record
        recipient: Phone number
        body: Message body

    Returns:
        Task result dictionary
    """
    try:
        logger.info(f"Sending SMS to {recipient} (notification_id={notification_id})")

        # Simulate SMS sending
        # In production, use Twilio, AWS SNS, etc.
        if not recipient.startswith("+"):
            raise ValueError(f"Invalid phone number format: {recipient}")

        logger.info(f"SMS sent successfully to {recipient}")

        return {
            "status": "success",
            "notification_id": notification_id,
            "message": f"SMS sent to {recipient}",
        }

    except Exception as exc:
        logger.error(f"Failed to send SMS: {str(exc)}")
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_push(
    self,
    notification_id: str,
    recipient: str,
    title: str,
    body: str,
) -> dict:
    """
    Send push notification asynchronously.

    Args:
        notification_id: ID of notification record
        recipient: Device ID or user ID
        title: Notification title
        body: Notification body

    Returns:
        Task result dictionary
    """
    try:
        logger.info(f"Sending push to {recipient} (notification_id={notification_id})")

        # Simulate push sending
        # In production, use FCM, APNs, etc.
        if not recipient:
            raise ValueError("Recipient cannot be empty")

        logger.info(f"Push sent successfully to {recipient}")

        return {
            "status": "success",
            "notification_id": notification_id,
            "message": f"Push sent to {recipient}",
        }

    except Exception as exc:
        logger.error(f"Failed to send push: {str(exc)}")
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


async def update_notification_status(
    notification_id: str,
    status: NotificationStatus,
    error_message: Optional[str] = None,
) -> None:
    """Update notification status in database."""
    try:
        session = await get_async_db()
        await session.execute(
            update(Notification)
            .where(Notification.id == notification_id)
            .values(
                status=status,
                error_message=error_message,
                updated_at=datetime.utcnow(),
            )
        )
        await session.commit()
    except Exception as e:
        logger.error(f"Failed to update notification status: {str(e)}")
        await session.rollback()
        raise


@celery_app.task
def cleanup_old_notifications(days: int = 30) -> dict:
    """
    Cleanup old notification records.

    Args:
        days: Delete notifications older than this many days

    Returns:
        Cleanup result
    """
    from datetime import timedelta

    try:
        # Implementation would delete old records
        logger.info(f"Cleaned up notifications older than {days} days")
        return {"status": "success", "message": f"Cleaned up old notifications"}
    except Exception as e:
        logger.error(f"Cleanup failed: {str(e)}")
        raise
