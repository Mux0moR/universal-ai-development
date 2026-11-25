"""Persistent SQLite audit log storage for Knowledge Base operations."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

import aiosqlite

logger = logging.getLogger(__name__)


class AuditLogStore:
    """Stores and retrieves administrative actions for Knowledge Base audit trail."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    async def init_db(self) -> None:
        """Initialize SQLite database schema for audit logging."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS knowledge_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    user_id INTEGER NOT NULL,
                    username TEXT NOT NULL,
                    action TEXT NOT NULL,
                    file_name TEXT,
                    file_size INTEGER,
                    chunks_count INTEGER,
                    details TEXT
                )
                """
            )
            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_audit_timestamp
                ON knowledge_audit_log (timestamp DESC)
                """
            )
            await db.commit()

    async def log_event(
        self,
        user_id: int,
        username: str,
        action: str,
        file_name: str | None = None,
        file_size: int | None = None,
        chunks_count: int | None = None,
        details: str | None = None,
    ) -> None:
        """Record an administrative audit event."""
        now = time.time()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO knowledge_audit_log (
                    timestamp, user_id, username, action, file_name, file_size, chunks_count, details
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (now, user_id, username, action, file_name, file_size, chunks_count, details),
            )
            await db.commit()

    async def get_recent_logs(self, limit: int = 10) -> list[dict[str, Any]]:
        """Retrieve recent audit events ordered newest first."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """
                SELECT id, timestamp, user_id, username, action, file_name, file_size, chunks_count, details
                FROM knowledge_audit_log
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (limit,),
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def prune_old_logs(self, retention_days: int = 365) -> int:
        """Delete audit log entries older than retention_days (storage limitation)."""
        if retention_days <= 0:
            return 0
        cutoff = time.time() - (retention_days * 86400)
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM knowledge_audit_log WHERE timestamp < ?",
                (cutoff,),
            )
            await db.commit()
            return int(cursor.rowcount or 0)
