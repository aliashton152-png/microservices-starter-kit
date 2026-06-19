"""Billing Service API routes."""
import uuid
from typing import Annotated, Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import Invoice, Payment, InvoiceStatus, PaymentStatus
from .deps import get_db, get_publisher
from .events import publish_payment_received, publish_payment_failed
from shared import EventPublisher
from shared.utils.exceptions import ValidationError, NotFoundError

router = APIRouter(tags=["billing"])


# Pydantic models
class InvoiceCreate(BaseModel):
    """Invoice creation request."""

    user_id: str
    amount: float
    currency: str = "USD"
    due_date: str
    description: Optional[str] = None


class InvoiceResponse(BaseModel):
    """Invoice response model."""

    id: str
    user_id: str
    amount: float
    currency: str
    status: str
    due_date: str
    description: Optional[str]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class PaymentCreate(BaseModel):
    """Payment creation request."""

    invoice_id: str
    user_id: str
    amount: float
    transaction_id: Optional[str] = None


class PaymentResponse(BaseModel):
    """Payment response model."""

    id: str
    invoice_id: str
    user_id: str
    amount: float
    currency: str
    status: str
    transaction_id: Optional[str]
    failure_reason: Optional[str]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


@router.post("/invoices", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    invoice_data: InvoiceCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> InvoiceResponse:
    """Create a new invoice."""
    if invoice_data.amount <= 0:
        raise ValidationError("Invoice amount must be positive")

    invoice = Invoice(
        id=str(uuid.uuid4()),
        user_id=invoice_data.user_id,
        amount=invoice_data.amount,
        currency=invoice_data.currency,
        due_date=invoice_data.due_date,
        description=invoice_data.description,
        status=InvoiceStatus.DRAFT,
    )

    db.add(invoice)
    await db.commit()
    await db.refresh(invoice)

    return InvoiceResponse(**invoice.to_dict())


@router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: str, db: Annotated[AsyncSession, Depends(get_db)]
) -> InvoiceResponse:
    """Get invoice by ID."""
    result = await db.execute(select(Invoice).where(Invoice.id == invoice_id))
    invoice = result.scalars().first()
    if not invoice:
        raise NotFoundError(f"Invoice {invoice_id} not found", "Invoice")
    return InvoiceResponse(**invoice.to_dict())


@router.get("/invoices", response_model=List[InvoiceResponse])
async def list_invoices(
    db: Annotated[AsyncSession, Depends(get_db)],
    user_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[InvoiceResponse]:
    """List invoices."""
    query = select(Invoice)
    if user_id:
        query = query.where(Invoice.user_id == user_id)
    query = query.offset(skip).limit(limit)

    result = await db.execute(query)
    invoices = result.scalars().all()
    return [InvoiceResponse(**invoice.to_dict()) for invoice in invoices]


@router.post("/payments", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def create_payment(
    payment_data: PaymentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    publisher: Annotated[EventPublisher, Depends(get_publisher)],
) -> PaymentResponse:
    """Create a new payment."""
    # Get invoice
    result = await db.execute(select(Invoice).where(Invoice.id == payment_data.invoice_id))
    invoice = result.scalars().first()
    if not invoice:
        raise NotFoundError(f"Invoice {payment_data.invoice_id} not found", "Invoice")

    if payment_data.amount <= 0:
        raise ValidationError("Payment amount must be positive")

    # Create payment
    payment = Payment(
        id=str(uuid.uuid4()),
        invoice_id=payment_data.invoice_id,
        user_id=payment_data.user_id,
        amount=payment_data.amount,
        currency=invoice.currency,
        status=PaymentStatus.PROCESSING,
        transaction_id=payment_data.transaction_id or str(uuid.uuid4()),
    )

    db.add(payment)
    await db.commit()
    await db.refresh(payment)

    # Simulate payment processing
    # In real system, this would call payment gateway
    await process_payment(payment, invoice, db, publisher)

    await db.refresh(payment)
    return PaymentResponse(**payment.to_dict())


@router.get("/payments/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: str, db: Annotated[AsyncSession, Depends(get_db)]
) -> PaymentResponse:
    """Get payment by ID."""
    result = await db.execute(select(Payment).where(Payment.id == payment_id))
    payment = result.scalars().first()
    if not payment:
        raise NotFoundError(f"Payment {payment_id} not found", "Payment")
    return PaymentResponse(**payment.to_dict())


async def process_payment(payment: Payment, invoice: Invoice, db: AsyncSession, publisher) -> None:
    """Process payment and publish events."""
    # Simulate payment processing
    import random
    success = random.random() > 0.1  # 90% success rate

    if success:
        payment.status = PaymentStatus.COMPLETED
        invoice.status = InvoiceStatus.PAID
        db.add(invoice)
        await db.commit()
        await publish_payment_received(publisher, payment)
    else:
        payment.status = PaymentStatus.FAILED
        payment.failure_reason = "Insufficient funds"
        db.add(payment)
        await db.commit()
        await publish_payment_failed(publisher, payment)
