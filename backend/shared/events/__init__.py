"""Event-driven communication module."""
from .models import (
    BaseEvent,
    EventType,
    EventTopic,
    UserCreatedEvent,
    UserUpdatedEvent,
    UserDeletedEvent,
    BillingPaymentReceivedEvent,
    BillingPaymentFailedEvent,
    BillingInvoiceCreatedEvent,
    NotificationSentEvent,
    NotificationFailedEvent,
    get_topic_for_event,
    deserialize_event,
)
from .publisher import EventPublisher, PublisherPool
from .consumer import EventConsumer, SyncEventConsumer

__all__ = [
    "BaseEvent",
    "EventType",
    "EventTopic",
    "UserCreatedEvent",
    "UserUpdatedEvent",
    "UserDeletedEvent",
    "BillingPaymentReceivedEvent",
    "BillingPaymentFailedEvent",
    "BillingInvoiceCreatedEvent",
    "NotificationSentEvent",
    "NotificationFailedEvent",
    "get_topic_for_event",
    "deserialize_event",
    "EventPublisher",
    "PublisherPool",
    "EventConsumer",
    "SyncEventConsumer",
]
