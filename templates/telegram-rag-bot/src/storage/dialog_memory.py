"""Asynchronous dialog memory storage with sliding window and TTL pruning."""

from __future__ import annotations

import datetime as dt
import logging
import time
from pathlib import Path
from typing import Any

import aiosqlite

logger = logging.getLogger(__name__)


class DialogMemory:
    """Manages short-term conversational memory with TTL expiration."""

    def __init__(self, db_path: Path, ttl_seconds: int = 7200) -> None:
        self.db_path = db_path
        self.ttl_seconds = ttl_seconds

    async def init_db(self) -> None:
        """Initialize SQLite database and tables."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS dialog_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_user_created
                ON dialog_history (user_id, created_at)
                """
            )
            await db.commit()

    async def add_turn(self, user_id: int, role: str, content: str) -> None:
        """Add a conversation turn (user or model)."""
        now = time.time()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO dialog_history (user_id, role, content, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, role, content, now),
            )
            # Prune expired messages for this user
            cutoff = now - self.ttl_seconds
            await db.execute(
                "DELETE FROM dialog_history WHERE user_id = ? AND created_at < ?",
                (user_id, cutoff),
            )
            await db.commit()

    async def get_history(self, user_id: int, limit: int = 10) -> list[dict[str, str]]:
        """Retrieve the last active conversation turns within TTL in chronological order."""
        now = time.time()
        cutoff = now - self.ttl_seconds
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                """
                SELECT role, content FROM (
                    SELECT role, content, created_at FROM dialog_history
                    WHERE user_id = ? AND created_at >= ?
                    ORDER BY created_at DESC
                    LIMIT ?
                )
                ORDER BY created_at ASC
                """,
                (user_id, cutoff, limit),
            ) as cursor:
                rows = await cursor.fetchall()
                return [{"role": r[0], "content": r[1]} for r in rows]

    async def clear_history(self, user_id: int) -> None:
        """Clear all conversation history for a specific user."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM dialog_history WHERE user_id = ?", (user_id,))
            await db.commit()

    async def export_user_data(self, user_id: int) -> list[dict[str, Any]]:
        """Export all stored active conversation turns for DSAR portability (GDPR/CCPA)."""
        now = time.time()
        cutoff = now - self.ttl_seconds
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                """
                SELECT role, content, created_at FROM dialog_history
                WHERE user_id = ? AND created_at >= ?
                ORDER BY created_at ASC
                """,
                (user_id, cutoff),
            ) as cursor:
                rows = await cursor.fetchall()
                return [
                    {
                        "role": r[0],
                        "content": r[1],
                        "created_at_utc": dt.datetime.fromtimestamp(
                            r[2], tz=dt.timezone.utc
                        ).isoformat(),
                    }
                    for r in rows
                ]
