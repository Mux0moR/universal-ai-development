"""Unit tests for the provider-agnostic Payment Layer blueprint and security rules."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import sys
import time
from pathlib import Path

import aiosqlite
import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
PAYMENTS_DIR = ROOT / "templates" / "payments"
SCRIPTS_DIR = ROOT / "scripts"
for path in (PAYMENTS_DIR, SCRIPTS_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import security_check  # noqa: E402
from ledger import DuplicateIdempotencyError, PaymentLedger  # noqa: E402
from models import CheckoutIntent, Money, PaymentStatus, WebhookEvent  # noqa: E402
from provider import MockPaymentProvider, verify_hmac_sha256_signature  # noqa: E402


def test_money_forbids_floats_and_invalid_values() -> None:
    """Ensure Money enforces positive integer minor units and ISO 4217 currency."""
    valid = Money(amount_minor=1999, currency="USD")
    assert valid.amount_minor == 1999
    assert valid.currency == "USD"

    stars = Money(amount_minor=250, currency="XTR")
    assert stars.currency == "XTR"

    with pytest.raises((TypeError, ValidationError)):
        Money(amount_minor=19.99, currency="USD")  # type: ignore[arg-type]

    with pytest.raises((TypeError, ValidationError)):
        Money(amount_minor=True, currency="USD")  # type: ignore[arg-type]

    with pytest.raises(ValidationError):
        Money(amount_minor=0, currency="USD")

    with pytest.raises(ValidationError):
        Money(amount_minor=100, currency="usd")


def test_hmac_webhook_signature_verification_and_replay_window() -> None:
    """Verify constant-time HMAC check on raw bytes and timestamp tolerance."""
    secret = "whsec_unit_test_secret"
    raw_body = b'{"event_id":"evt_1","status":"COMMITTED"}'
    ts = 1_700_000_000
    signed_payload = f"{ts}.".encode("utf-8") + raw_body
    sig = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()

    assert (
        verify_hmac_sha256_signature(
            raw_body=raw_body,
            signature_hex=f"sha256={sig}",
            secret=secret,
            timestamp=ts,
            max_age_seconds=300,
            now_ts=ts + 60,
        )
        is True
    )

    # Expired timestamp (> 300s)
    assert (
        verify_hmac_sha256_signature(
            raw_body=raw_body,
            signature_hex=sig,
            secret=secret,
            timestamp=ts,
            max_age_seconds=300,
            now_ts=ts + 301,
        )
        is False
    )

    # Tampered payload
    assert (
        verify_hmac_sha256_signature(
            raw_body=b'{"event_id":"evt_1","status":"REFUNDED"}',
            signature_hex=sig,
            secret=secret,
            timestamp=ts,
            now_ts=ts + 10,
        )
        is False
    )


def test_payment_ledger_two_phase_idempotency_and_reconciliation(tmp_path: Path) -> None:
    """Verify Two-Phase Intent transitions, duplicate rejection, and stale detection."""

    async def run_test() -> None:
        db_path = tmp_path / "payments.sqlite3"
        ledger = PaymentLedger(db_path=db_path)
        await ledger.init_db()

        provider = MockPaymentProvider(webhook_secret="secret_123")
        intent = CheckoutIntent(
            intent_id="intent_0001",
            idempotency_key="order_0001_attempt_1",
            user_id="user_42",
            provider="mock",
            money=Money(amount_minor=2900, currency="EUR"),
            description="Pro Subscription",
        )

        # 1. Create intent -> CREATED
        await ledger.create_intent(intent)
        stored = await ledger.get_intent("intent_0001")
        assert stored is not None
        assert stored["status"] == PaymentStatus.CREATED.value

        # Duplicate idempotency_key must fail
        intent_dup = intent.model_copy(update={"intent_id": "intent_0002"})
        with pytest.raises(DuplicateIdempotencyError):
            await ledger.create_intent(intent_dup)

        # 2. Mark IN_FLIGHT
        checkout = await provider.create_checkout(intent)
        await ledger.mark_in_flight("intent_0001", checkout.provider_payment_id)

        # 3. Signed webhook arrives -> COMMITTED
        now_ts = int(time.time())
        body_dict = {
            "event_id": "evt_success_1",
            "intent_id": "intent_0001",
            "provider_payment_id": checkout.provider_payment_id,
            "status": "COMMITTED",
            "amount_minor": 2900,
            "currency": "EUR",
        }
        raw_body = json.dumps(body_dict).encode("utf-8")
        sig = hmac.new(
            b"secret_123",
            f"{now_ts}.".encode("utf-8") + raw_body,
            hashlib.sha256,
        ).hexdigest()

        event = provider.verify_webhook(
            raw_body,
            {"X-Webhook-Signature": sig, "X-Webhook-Timestamp": str(now_ts)},
        )
        assert await ledger.apply_webhook_event(event) is True
        # Duplicate replay of the exact same webhook must return False (no double grant)
        assert await ledger.apply_webhook_event(event) is False

        stored_after = await ledger.get_intent("intent_0001")
        assert stored_after is not None
        assert stored_after["status"] == PaymentStatus.COMMITTED.value

        # 4. Amount mismatch on new event must raise ValueError
        bad_event = WebhookEvent(
            provider="mock",
            provider_event_id="evt_tampered_amount",
            intent_id="intent_0001",
            provider_payment_id=checkout.provider_payment_id,
            target_status=PaymentStatus.REFUNDED,
            amount_minor=100,
            currency="EUR",
        )
        with pytest.raises(ValueError, match="Amount/currency mismatch"):
            await ledger.apply_webhook_event(bad_event)

        # 5. Stale IN_FLIGHT detection for Pre-flight Reconciliation
        stale_intent = CheckoutIntent(
            intent_id="intent_stale_1",
            idempotency_key="order_stale_1",
            user_id="user_99",
            provider="mock",
            money=Money(amount_minor=500, currency="USD"),
            description="Credit Top-up",
        )
        await ledger.create_intent(stale_intent)
        await ledger.mark_in_flight("intent_stale_1", "mock_pay_stale")
        async with aiosqlite.connect(db_path) as db:
            await db.execute(
                "UPDATE payment_intents SET updated_at = ? WHERE intent_id = ?",
                (time.time() - 3600, "intent_stale_1"),
            )
            await db.commit()

        stale = await ledger.get_stale_in_flight(older_than_seconds=900)
        assert [r["intent_id"] for r in stale] == ["intent_stale_1"]

    asyncio.run(run_test())


def test_security_scanner_detects_payment_secrets_and_validates_migration(tmp_path: Path) -> None:
    """Verify security_check catches live Stripe keys/webhook secrets and allows payment SQL."""
    bad_file = tmp_path / "billing.py"
    fake_live_key = "sk_live_" + "AbCdEfGhIjKlMnOpQrStUvWx12"
    fake_wh_secret = "whsec_" + "ZyXwVuTsRqPoNmLkJiHgFeDc98"
    bad_file.write_text(
        f'STRIPE_KEY = "{fake_live_key}"\nWEBHOOK = "{fake_wh_secret}"\n',
        encoding="utf-8",
    )

    violations = security_check.scan_file(bad_file)
    assert any("Stripe Live Secret Key" in v for v in violations)
    assert any("Stripe Webhook Signing Secret" in v for v in violations)

    migration = PAYMENTS_DIR / "migrations" / "001_create_payments_ledger.sql"
    assert security_check.scan_file(migration) == []
