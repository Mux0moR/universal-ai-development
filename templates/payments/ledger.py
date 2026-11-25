"""Idempotent Two-Phase Intent payment ledger backed by SQLite (aiosqlite)."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import aiosqlite

from models import CheckoutIntent, PaymentStatus, WebhookEvent


class DuplicateIdempotencyError(Exception):
    """Raised when attempting to create two distinct intents with the same idempotency_key."""


class PaymentLedger:
    """Stores payment intents and deduplicates incoming provider webhook events."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    async def init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS payment_intents (
                    intent_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    user_id TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    provider_payment_id TEXT,
                    amount_minor INTEGER NOT NULL CHECK (amount_minor > 0),
                    currency TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS payment_webhook_events (
                    provider TEXT NOT NULL,
                    provider_event_id TEXT NOT NULL,
                    intent_id TEXT NOT NULL,
                    target_status TEXT NOT NULL,
                    received_at REAL NOT NULL,
                    PRIMARY KEY (provider, provider_event_id)
                )
                """
            )
            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_payment_status_updated
                ON payment_intents (status, updated_at)
                """
            )
            await db.commit()

    async def create_intent(self, intent: CheckoutIntent) -> None:
        """Persist CREATED intent; raise DuplicateIdempotencyError on duplicate key."""
        now = time.time()
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute(
                    """
                    INSERT INTO payment_intents (
                        intent_id, idempotency_key, user_id, provider,
                        amount_minor, currency, status, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        intent.intent_id,
                        intent.idempotency_key,
                        intent.user_id,
                        intent.provider,
                        intent.money.amount_minor,
                        intent.money.currency,
                        PaymentStatus.CREATED.value,
                        now,
                        now,
                    ),
                )
                await db.commit()
            except aiosqlite.IntegrityError as exc:
                raise DuplicateIdempotencyError(
                    f"Idempotency key already registered: {intent.idempotency_key}"
                ) from exc

    async def mark_in_flight(self, intent_id: str, provider_payment_id: str) -> None:
        """Transition CREATED -> IN_FLIGHT once checkout session is initialized."""
        now = time.time()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE payment_intents
                SET status = ?, provider_payment_id = ?, updated_at = ?
                WHERE intent_id = ? AND status = ?
                """,
                (
                    PaymentStatus.IN_FLIGHT.value,
                    provider_payment_id,
                    now,
                    intent_id,
                    PaymentStatus.CREATED.value,
                ),
            )
            await db.commit()

    async def apply_webhook_event(self, event: WebhookEvent) -> bool:
        """Idempotently apply a verified webhook event.

        Returns True if state transitioned (caller should grant/revoke entitlement),
        or False if this (provider, provider_event_id) was already processed.
        """
        now = time.time()
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # 1. Deduplicate incoming provider event
            try:
                await db.execute(
                    """
                    INSERT INTO payment_webhook_events (
                        provider, provider_event_id, intent_id, target_status, received_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        event.provider,
                        event.provider_event_id,
                        event.intent_id,
                        event.target_status.value,
                        now,
                    ),
                )
            except aiosqlite.IntegrityError:
                return False

            # 2. Verify amount/currency match stored intent before committing
            async with db.execute(
                "SELECT amount_minor, currency, status FROM payment_intents WHERE intent_id = ?",
                (event.intent_id,),
            ) as cursor:
                row = await cursor.fetchone()
                if row is None:
                    raise ValueError(f"Unknown intent_id: {event.intent_id}")
                if row["amount_minor"] != event.amount_minor or row["currency"] != event.currency:
                    raise ValueError(
                        f"Amount/currency mismatch for {event.intent_id}: "
                        f"expected {row['amount_minor']} {row['currency']}, "
                        f"got {event.amount_minor} {event.currency}"
                    )

            # 3. Apply valid state transition
            await db.execute(
                """
                UPDATE payment_intents
                SET status = ?, provider_payment_id = ?, updated_at = ?
                WHERE intent_id = ?
                """,
                (event.target_status.value, event.provider_payment_id, now, event.intent_id),
            )
            await db.commit()
            return True

    async def get_intent(self, intent_id: str) -> dict[str, Any] | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM payment_intents WHERE intent_id = ?", (intent_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def get_stale_in_flight(self, older_than_seconds: int = 900) -> list[dict[str, Any]]:
        """Return IN_FLIGHT intents older than threshold for Pre-Flight Reconciliation."""
        cutoff = time.time() - older_than_seconds
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """
                SELECT * FROM payment_intents
                WHERE status = ? AND updated_at < ?
                ORDER BY updated_at ASC
                """,
                (PaymentStatus.IN_FLIGHT.value, cutoff),
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]
