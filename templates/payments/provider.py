"""Payment provider protocol, HMAC webhook verification, and mock adapter."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import uuid
from typing import Protocol

from models import CheckoutIntent, CheckoutResult, PaymentStatus, WebhookEvent


def verify_hmac_sha256_signature(
    raw_body: bytes,
    signature_hex: str,
    secret: str,
    timestamp: int | None = None,
    max_age_seconds: int = 300,
    now_ts: int | None = None,
) -> bool:
    """Verify HMAC-SHA256 webhook signature on raw bytes with optional replay window."""
    if not secret or not signature_hex:
        return False

    if timestamp is not None:
        current = now_ts if now_ts is not None else int(time.time())
        if abs(current - timestamp) > max_age_seconds:
            return False
        signed_payload = f"{timestamp}.".encode("utf-8") + raw_body
    else:
        signed_payload = raw_body

    expected = hmac.new(
        secret.encode("utf-8"),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()

    normalized_sig = signature_hex.strip().lower()
    if normalized_sig.startswith("sha256="):
        normalized_sig = normalized_sig[len("sha256="):]

    return hmac.compare_digest(expected, normalized_sig)


class PaymentProvider(Protocol):
    """Uniform interface implemented by Stripe, Paddle, YooKassa, or Telegram Stars adapters."""

    name: str

    async def create_checkout(self, intent: CheckoutIntent) -> CheckoutResult: ...

    def verify_webhook(self, raw_body: bytes, headers: dict[str, str]) -> WebhookEvent: ...

    async def fetch_payment_status(self, provider_payment_id: str) -> PaymentStatus: ...

    async def refund_payment(self, provider_payment_id: str, amount_minor: int | None = None) -> bool: ...


class MockPaymentProvider:
    """Deterministic in-memory provider for local development and automated testing."""

    name = "mock"

    def __init__(self, webhook_secret: str = "test_webhook_secret_value") -> None:
        self.webhook_secret = webhook_secret
        self._payments: dict[str, PaymentStatus] = {}

    async def create_checkout(self, intent: CheckoutIntent) -> CheckoutResult:
        provider_payment_id = f"mock_pay_{uuid.uuid4().hex[:12]}"
        self._payments[provider_payment_id] = PaymentStatus.IN_FLIGHT
        return CheckoutResult(
            provider_payment_id=provider_payment_id,
            checkout_url=f"https://checkout.example.test/pay/{provider_payment_id}",
            status=PaymentStatus.IN_FLIGHT,
        )

    def verify_webhook(self, raw_body: bytes, headers: dict[str, str]) -> WebhookEvent:
        lower_headers = {k.lower(): v for k, v in headers.items()}
        signature = lower_headers.get("x-webhook-signature", "")
        ts_raw = lower_headers.get("x-webhook-timestamp")
        timestamp = int(ts_raw) if ts_raw is not None else None

        if not verify_hmac_sha256_signature(
            raw_body=raw_body,
            signature_hex=signature,
            secret=self.webhook_secret,
            timestamp=timestamp,
        ):
            raise ValueError("Invalid or expired webhook signature.")

        payload = json.loads(raw_body.decode("utf-8"))
        return WebhookEvent(
            provider=self.name,
            provider_event_id=str(payload["event_id"]),
            intent_id=str(payload["intent_id"]),
            provider_payment_id=str(payload["provider_payment_id"]),
            target_status=PaymentStatus(payload["status"]),
            amount_minor=int(payload["amount_minor"]),
            currency=str(payload["currency"]),
        )

    async def fetch_payment_status(self, provider_payment_id: str) -> PaymentStatus:
        return self._payments.get(provider_payment_id, PaymentStatus.FAILED)

    async def refund_payment(self, provider_payment_id: str, amount_minor: int | None = None) -> bool:
        if provider_payment_id not in self._payments:
            return False
        self._payments[provider_payment_id] = PaymentStatus.REFUNDED
        return True
