"""User Service event publishing."""
import uuid
from datetime import datetime
import logging
from .models import User
from shared.events import EventPublisher, UserCreatedEvent, UserUpdatedEvent, UserDeletedEvent

logger = logging.getLogger(__name__)


async def publish_user_created(publisher: EventPublisher, user: User) -> None:
    """Publish user.created event."""
    try:
        event = UserCreatedEvent(
            event_id=str(uuid.uuid4()),
            aggregate_id=user.id,
            source_service="user-service",
            data=UserCreatedEvent.UserData(
                email=user.email,
                name=user.name,
                created_at=user.created_at,
            ),
        )
        await publisher.publish_event(event)
        logger.info(f"Published user.created event for user {user.id}")
    except Exception as e:
        logger.error(f"Failed to publish user.created event: {str(e)}")
        raise


async def publish_user_updated(publisher: EventPublisher, user: User) -> None:
    """Publish user.updated event."""
    try:
        event = UserUpdatedEvent(
            event_id=str(uuid.uuid4()),
            aggregate_id=user.id,
            source_service="user-service",
            data=UserUpdatedEvent.UserData(
                email=user.email,
                name=user.name,
                updated_at=user.updated_at,
            ),
        )
        await publisher.publish_event(event)
        logger.info(f"Published user.updated event for user {user.id}")
    except Exception as e:
        logger.error(f"Failed to publish user.updated event: {str(e)}")
        raise


async def publish_user_deleted(publisher: EventPublisher, user_id: str) -> None:
    """Publish user.deleted event."""
    try:
        event = UserDeletedEvent(
            event_id=str(uuid.uuid4()),
            aggregate_id=user_id,
            source_service="user-service",
            data=UserDeletedEvent.UserData(
                deleted_at=datetime.utcnow(),
            ),
        )
        await publisher.publish_event(event)
        logger.info(f"Published user.deleted event for user {user_id}")
    except Exception as e:
        logger.error(f"Failed to publish user.deleted event: {str(e)}")
        raise
