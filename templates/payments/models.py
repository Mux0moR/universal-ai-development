"""Strict domain models for payment processing (zero floating-point money)."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class PaymentStatus(str, Enum):
    """Two-Phase Intent lifecycle states for a payment transaction."""

    CREATED = "CREATED"
    IN_FLIGHT = "IN_FLIGHT"
    COMMITTED = "COMMITTED"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"


class Money(BaseModel):
    """Monetary value strictly in integer minor units (e.g. cents, kopecks, XTR Stars)."""

    amount_minor: int = Field(..., gt=0, description="Positive integer in smallest currency unit")
    currency: str = Field(..., min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")

    @field_validator("amount_minor", mode="before")
    @classmethod
    def forbid_float_money(cls, value: Any) -> int:
        if isinstance(value, (float, bool)):
            raise TypeError("Money amount_minor must be an integer minor unit, never float or bool.")
        return int(value)


class ReceiptItem(BaseModel):
    """Fiscal line item for 54-FZ / VAT / invoicing gateways."""

    title: str = Field(..., min_length=1, max_length=128)
    quantity: int = Field(default=1, ge=1)
    unit_amount_minor: int = Field(..., gt=0)
    vat_code: str = Field(default="none", description="Gateway tax/VAT code")


class CheckoutIntent(BaseModel):
    """Outgoing payment intent anchored by an immutable idempotency key."""

    intent_id: str = Field(..., min_length=8, max_length=64)
    idempotency_key: str = Field(..., min_length=8, max_length=128)
    user_id: str = Field(..., min_length=1, max_length=128)
    provider: str = Field(..., min_length=2, max_length=32)
    money: Money
    description: str = Field(..., min_length=1, max_length=256)
    receipt_items: list[ReceiptItem] = Field(default_factory=list)
    metadata: dict[str, str] = Field(default_factory=dict)


class CheckoutResult(BaseModel):
    """Result returned by provider.create_checkout()."""

    provider_payment_id: str
    checkout_url: str
    status: PaymentStatus = PaymentStatus.IN_FLIGHT


class WebhookEvent(BaseModel):
    """Normalized, cryptographically verified incoming payment webhook."""

    provider: str
    provider_event_id: str = Field(..., min_length=1, max_length=128)
    intent_id: str = Field(..., min_length=1, max_length=64)
    provider_payment_id: str = Field(..., min_length=1, max_length=128)
    target_status: PaymentStatus
    amount_minor: int = Field(..., gt=0)
    currency: str = Field(..., min_length=3, max_length=3)
