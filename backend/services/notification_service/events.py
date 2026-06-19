"""Notification Service event consuming and handling."""
import uuid
import logging
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import Notification, NotificationType, NotificationStatus
from .tasks import send_email, send_sms, send_push
from shared.events import (
    EventConsumer,
    EventType,
    EventTopic,
    UserCreatedEvent,
    BillingPaymentReceivedEvent,
    BillingPaymentFailedEvent,
)

logger = logging.getLogger(__name__)


# Event Handlers
async def handle_user_created(
    event: UserCreatedEvent,
    db: AsyncSession,
) -> None:
    """Handle user.created event - send welcome email."""
    try:
        logger.info(f"Processing user.created event for user {event.aggregate_id}")

        # Create notification record
        notification = Notification(
            id=str(uuid.uuid4()),
            user_id=event.aggregate_id,
            notification_type=NotificationType.EMAIL,
            recipient=event.data.email,
            subject="Welcome to Microservices Platform",
            body=f"Welcome {event.data.name}! Your account has been created.",
            status=NotificationStatus.PENDING,
            event_id=event.event_id,
        )

        db.add(notification)
        await db.commit()

        # Queue async email task
        send_email.delay(
            notification_id=notification.id,
            recipient=notification.recipient,
            subject=notification.subject,
            body=notification.body,
        )

        logger.info(f"Queued welcome email for user {event.aggregate_id}")

    except Exception as e:
        logger.error(f"Error handling user.created event: {str(e)}")
        await db.rollback()
        raise


async def handle_payment_received(
    event: BillingPaymentReceivedEvent,
    db: AsyncSession,
) -> None:
    """Handle billing.payment.received event - send payment confirmation."""
    try:
        logger.info(f"Processing payment.received event for user {event.data.user_id}")

        # Create notification record
        notification = Notification(
            id=str(uuid.uuid4()),
            user_id=event.data.user_id,
            notification_type=NotificationType.EMAIL,
            recipient="",  # Would be looked up from user service
            subject="Payment Received",
            body=f"Payment of ${event.data.amount} {event.data.currency} has been received. Thank you!",
            status=NotificationStatus.PENDING,
            event_id=event.event_id,
        )

        db.add(notification)
        await db.commit()

        # Queue async email task
        send_email.delay(
            notification_id=notification.id,
            recipient=notification.recipient,
            subject=notification.subject,
            body=notification.body,
        )

        logger.info(f"Queued payment confirmation email for user {event.data.user_id}")

    except Exception as e:
        logger.error(f"Error handling payment.received event: {str(e)}")
        await db.rollback()
        raise


async def handle_payment_failed(
    event: BillingPaymentFailedEvent,
    db: AsyncSession,
) -> None:
    """Handle billing.payment.failed event - send failure notification."""
    try:
        logger.info(f"Processing payment.failed event for user {event.data.user_id}")

        # Create notification record
        notification = Notification(
            id=str(uuid.uuid4()),
            user_id=event.data.user_id,
            notification_type=NotificationType.EMAIL,
            recipient="",  # Would be looked up from user service
            subject="Payment Failed",
            body=f"Payment of ${event.data.amount} failed: {event.data.failure_reason}. Please try again.",
            status=NotificationStatus.PENDING,
            event_id=event.event_id,
        )

        db.add(notification)
        await db.commit()

        # Queue async email task
        send_email.delay(
            notification_id=notification.id,
            recipient=notification.recipient,
            subject=notification.subject,
            body=notification.body,
        )

        logger.info(f"Queued payment failure notification for user {event.data.user_id}")

    except Exception as e:
        logger.error(f"Error handling payment.failed event: {str(e)}")
        await db.rollback()
        raise


def create_notification_consumer(
    bootstrap_servers: str,
    group_id: str,
) -> EventConsumer:
    """Create configured event consumer for notification service."""
    consumer = EventConsumer(
        bootstrap_servers=bootstrap_servers,
        group_id=group_id,
        topics=[EventTopic.USER_EVENTS, EventTopic.BILLING_EVENTS],
    )

    # Register handlers
    consumer.register_handler(EventType.USER_CREATED, handle_user_created)
    consumer.register_handler(EventType.BILLING_PAYMENT_RECEIVED, handle_payment_received)
    consumer.register_handler(EventType.BILLING_PAYMENT_FAILED, handle_payment_failed)

    return consumer
