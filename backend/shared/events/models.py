"""Event schema definitions for all microservices."""
from typing import Any, Dict, Optional
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class EventType(str, Enum):
    """Event type enumeration."""

    # User events
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DELETED = "user.deleted"

    # Billing events
    BILLING_PAYMENT_RECEIVED = "billing.payment.received"
    BILLING_PAYMENT_FAILED = "billing.payment.failed"
    BILLING_INVOICE_CREATED = "billing.invoice.created"

    # Notification events
    NOTIFICATION_SENT = "notification.sent"
    NOTIFICATION_FAILED = "notification.failed"


class EventTopic(str, Enum):
    """Kafka topic mapping."""

    USER_EVENTS = "user-events"
    BILLING_EVENTS = "billing-events"
    NOTIFICATION_EVENTS = "notification-events"


def get_topic_for_event(event_type: EventType) -> EventTopic:
    """Get Kafka topic for given event type."""
    topic_mapping = {
        EventType.USER_CREATED: EventTopic.USER_EVENTS,
        EventType.USER_UPDATED: EventTopic.USER_EVENTS,
        EventType.USER_DELETED: EventTopic.USER_EVENTS,
        EventType.BILLING_PAYMENT_RECEIVED: EventTopic.BILLING_EVENTS,
        EventType.BILLING_PAYMENT_FAILED: EventTopic.BILLING_EVENTS,
        EventType.BILLING_INVOICE_CREATED: EventTopic.BILLING_EVENTS,
        EventType.NOTIFICATION_SENT: EventTopic.NOTIFICATION_EVENTS,
        EventType.NOTIFICATION_FAILED: EventTopic.NOTIFICATION_EVENTS,
    }
    return topic_mapping.get(event_type, EventTopic.USER_EVENTS)


class BaseEvent(BaseModel):
    """Base event model with common fields."""

    event_id: str = Field(..., description="Unique event identifier for idempotency")
    event_type: EventType = Field(..., description="Type of event")
    aggregate_id: str = Field(..., description="ID of the aggregate this event relates to")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: int = Field(default=1, description="Event schema version")
    source_service: str = Field(..., description="Service that produced this event")
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = False


# User Events
class UserCreatedEvent(BaseEvent):
    """Event published when a new user is created."""

    event_type: EventType = Field(default=EventType.USER_CREATED)

    class UserData(BaseModel):
        email: str
        name: str
        created_at: datetime

    data: UserData = Field(..., description="User creation data")


class UserUpdatedEvent(BaseEvent):
    """Event published when a user is updated."""

    event_type: EventType = Field(default=EventType.USER_UPDATED)

    class UserData(BaseModel):
        email: Optional[str] = None
        name: Optional[str] = None
        updated_at: datetime

    data: UserData = Field(..., description="User update data")


class UserDeletedEvent(BaseEvent):
    """Event published when a user is deleted."""

    event_type: EventType = Field(default=EventType.USER_DELETED)

    class UserData(BaseModel):
        deleted_at: datetime

    data: UserData = Field(..., description="User deletion data")


# Billing Events
class BillingPaymentReceivedEvent(BaseEvent):
    """Event published when a payment is received."""

    event_type: EventType = Field(default=EventType.BILLING_PAYMENT_RECEIVED)

    class PaymentData(BaseModel):
        user_id: str
        invoice_id: str
        amount: float
        currency: str = "USD"
        processed_at: datetime

    data: PaymentData = Field(..., description="Payment data")


class BillingPaymentFailedEvent(BaseEvent):
    """Event published when a payment fails."""

    event_type: EventType = Field(default=EventType.BILLING_PAYMENT_FAILED)

    class PaymentData(BaseModel):
        user_id: str
        invoice_id: str
        amount: float
        failure_reason: str
        failed_at: datetime

    data: PaymentData = Field(..., description="Payment failure data")


class BillingInvoiceCreatedEvent(BaseEvent):
    """Event published when an invoice is created."""

    event_type: EventType = Field(default=EventType.BILLING_INVOICE_CREATED)

    class InvoiceData(BaseModel):
        user_id: str
        amount: float
        currency: str = "USD"
        due_date: datetime
        created_at: datetime

    data: InvoiceData = Field(..., description="Invoice data")


# Notification Events
class NotificationSentEvent(BaseEvent):
    """Event published when notification is sent."""

    event_type: EventType = Field(default=EventType.NOTIFICATION_SENT)

    class NotificationData(BaseModel):
        user_id: str
        notification_type: str  # "email", "sms", etc.
        sent_at: datetime

    data: NotificationData = Field(..., description="Notification data")


class NotificationFailedEvent(BaseEvent):
    """Event published when notification fails."""

    event_type: EventType = Field(default=EventType.NOTIFICATION_FAILED)

    class NotificationData(BaseModel):
        user_id: str
        notification_type: str
        failure_reason: str
        failed_at: datetime

    data: NotificationData = Field(..., description="Notification failure data")


# Event Registry for deserialization
EVENT_TYPE_TO_CLASS = {
    EventType.USER_CREATED: UserCreatedEvent,
    EventType.USER_UPDATED: UserUpdatedEvent,
    EventType.USER_DELETED: UserDeletedEvent,
    EventType.BILLING_PAYMENT_RECEIVED: BillingPaymentReceivedEvent,
    EventType.BILLING_PAYMENT_FAILED: BillingPaymentFailedEvent,
    EventType.BILLING_INVOICE_CREATED: BillingInvoiceCreatedEvent,
    EventType.NOTIFICATION_SENT: NotificationSentEvent,
    EventType.NOTIFICATION_FAILED: NotificationFailedEvent,
}


def deserialize_event(event_dict: Dict[str, Any]) -> BaseEvent:
    """Deserialize event from dictionary."""
    event_type = EventType(event_dict.get("event_type"))
    event_class = EVENT_TYPE_TO_CLASS.get(event_type, BaseEvent)
    return event_class(**event_dict)
