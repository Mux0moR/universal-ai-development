"""Unit tests for AuditLogStore persistent SQLite audit trail."""

from __future__ import annotations

import asyncio
from pathlib import Path

from src.storage.audit_log import AuditLogStore


def test_audit_log_store_lifecycle(tmp_path: Path) -> None:
    async def run_test() -> None:
        db_file = tmp_path / "test_audit.sqlite3"
        store = AuditLogStore(db_path=db_file)
        await store.init_db()

        # Check empty initially
        logs = await store.get_recent_logs(10)
        assert len(logs) == 0

        # Log an upload
        await store.log_event(
            user_id=101,
            username="@ingvar",
            action="UPLOAD",
            file_name="security_policy.md",
            file_size=2048,
            chunks_count=4,
        )

        # Log a reindex
        await store.log_event(
            user_id=101,
            username="@ingvar",
            action="REINDEX",
            chunks_count=10,
            details="3 files",
        )

        # Log a delete
        await store.log_event(
            user_id=102,
            username="@editor",
            action="DELETE",
            file_name="old_manual.md",
            chunks_count=8,
        )

        recent = await store.get_recent_logs(2)
        assert len(recent) == 2
        # Newest first
        assert recent[0]["action"] == "DELETE"
        assert recent[0]["file_name"] == "old_manual.md"
        assert recent[0]["user_id"] == 102
        assert recent[1]["action"] == "REINDEX"

        all_logs = await store.get_recent_logs(10)
        assert len(all_logs) == 3
        assert all_logs[2]["action"] == "UPLOAD"
        assert all_logs[2]["file_name"] == "security_policy.md"

    asyncio.run(run_test())
