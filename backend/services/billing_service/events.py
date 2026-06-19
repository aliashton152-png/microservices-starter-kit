"""Billing Service event publishing and consuming."""
import uuid
import logging
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import Invoice, Payment
from shared.events import (
    EventPublisher,
    EventConsumer,
    EventType,
    EventTopic,
    BillingPaymentReceivedEvent,
    BillingPaymentFailedEvent,
    BillingInvoiceCreatedEvent,
    UserCreatedEvent,
)

logger = logging.getLogger(__name__)


# Event Publishing
async def publish_payment_received(publisher: EventPublisher, payment: Payment) -> None:
    """Publish billing.payment.received event."""
    try:
        event = BillingPaymentReceivedEvent(
            event_id=str(uuid.uuid4()),
            aggregate_id=payment.id,
            source_service="billing-service",
            data=BillingPaymentReceivedEvent.PaymentData(
                user_id=payment.user_id,
                invoice_id=payment.invoice_id,
                amount=payment.amount,
                currency=payment.currency,
                processed_at=datetime.utcnow(),
            ),
        )
        await publisher.publish_event(event)
        logger.info(f"Published payment.received event for payment {payment.id}")
    except Exception as e:
        logger.error(f"Failed to publish payment.received event: {str(e)}")
        raise


async def publish_payment_failed(publisher: EventPublisher, payment: Payment) -> None:
    """Publish billing.payment.failed event."""
    try:
        event = BillingPaymentFailedEvent(
            event_id=str(uuid.uuid4()),
            aggregate_id=payment.id,
            source_service="billing-service",
            data=BillingPaymentFailedEvent.PaymentData(
                user_id=payment.user_id,
                invoice_id=payment.invoice_id,
                amount=payment.amount,
                failure_reason=payment.failure_reason or "Unknown error",
                failed_at=datetime.utcnow(),
            ),
        )
        await publisher.publish_event(event)
        logger.info(f"Published payment.failed event for payment {payment.id}")
    except Exception as e:
        logger.error(f"Failed to publish payment.failed event: {str(e)}")
        raise


async def publish_invoice_created(publisher: EventPublisher, invoice: Invoice) -> None:
    """Publish billing.invoice.created event."""
    try:
        event = BillingInvoiceCreatedEvent(
            event_id=str(uuid.uuid4()),
            aggregate_id=invoice.id,
            source_service="billing-service",
            data=BillingInvoiceCreatedEvent.InvoiceData(
                user_id=invoice.user_id,
                amount=invoice.amount,
                currency=invoice.currency,
                due_date=invoice.due_date,
                created_at=invoice.created_at,
            ),
        )
        await publisher.publish_event(event)
        logger.info(f"Published invoice.created event for invoice {invoice.id}")
    except Exception as e:
        logger.error(f"Failed to publish invoice.created event: {str(e)}")
        raise


# Event Consuming
async def handle_user_created(event: UserCreatedEvent, db: AsyncSession, publisher: EventPublisher) -> None:
    """Handle user.created event - create initial invoice."""
    try:
        logger.info(f"Processing user.created event for user {event.aggregate_id}")

        # Check if invoice already exists (idempotency)
        result = await db.execute(select(Invoice).where(Invoice.user_id == event.aggregate_id))
        if result.scalars().first():
            logger.info(f"Invoice already exists for user {event.aggregate_id}")
            return

        # Create first invoice
        invoice = Invoice(
            id=str(uuid.uuid4()),
            user_id=event.aggregate_id,
            amount=99.99,
            currency="USD",
            due_date="2024-02-28",
            description="Initial invoice for new user",
            status="draft",
        )

        db.add(invoice)
        await db.commit()

        # Publish invoice.created event
        await publish_invoice_created(publisher, invoice)
        logger.info(f"Created initial invoice for user {event.aggregate_id}")

    except Exception as e:
        logger.error(f"Error handling user.created event: {str(e)}")
        await db.rollback()
        raise


def create_billing_consumer(
    bootstrap_servers: str,
    group_id: str,
) -> EventConsumer:
    """Create configured event consumer for billing service."""
    consumer = EventConsumer(
        bootstrap_servers=bootstrap_servers,
        group_id=group_id,
        topics=[EventTopic.USER_EVENTS],
    )

    # Register handlers
    consumer.register_handler(EventType.USER_CREATED, handle_user_created)

    return consumer
