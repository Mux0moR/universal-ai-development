"""Unit tests for runtime PII redaction, DSAR /export_data, /privacy, and audit retention."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import aiosqlite
from pydantic import SecretStr

from src.config import Settings
from src.handlers.commands import handle_export_data, handle_privacy
from src.services.alert_service import send_admin_alert
from src.storage.audit_log import AuditLogStore
from src.storage.dialog_memory import DialogMemory
from src.utils.pii_sanitizer import PIIRedactingFilter, mask_pii


def test_mask_pii_redacts_sensitive_patterns() -> None:
    raw = (
        "Contact john.doe@example.com or +1-555-234-5678 from 192.168.1.42 "
        "with card 4111-2222-3333-4444 and token sk-1234567890abcdefghij1234"
    )
    masked = mask_pii(raw)
    assert "john.doe@example.com" not in masked
    assert "j***@example.com" in masked
    assert "555-234-5678" not in masked
    assert "[REDACTED_PHONE]" in masked
    assert "192.168.1.42" not in masked
    assert "[REDACTED_IP]" in masked
    assert "4111-2222-3333-4444" not in masked
    assert "[REDACTED_CARD]" in masked
    assert "sk-1234567890" not in masked
    assert "[REDACTED_TOKEN]" in masked


def test_pii_redacting_log_filter() -> None:
    flt = PIIRedactingFilter()
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="x.py",
        lineno=1,
        msg="Failed login for alice@company.org from 10.0.0.5",
        args=(),
        exc_info=None,
    )
    assert flt.filter(record) is True
    assert "alice@company.org" not in record.msg
    assert "10.0.0.5" not in record.msg


def test_send_admin_alert_redacts_pii_when_enabled() -> None:
    async def run_test() -> None:
        bot = MagicMock()
        bot.send_message = AsyncMock()
        settings = Settings(
            telegram_bot_token=SecretStr("123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"),
            gemini_api_key=SecretStr("mock_key"),
            admin_chat_id=-100123456,
            pii_redact_logs=True,
        )
        await send_admin_alert(
            bot,
            settings,
            "Crash",
            "User bob@example.com sent IP 8.8.8.8",
            level="ERROR",
        )
        sent_text = bot.send_message.await_args.kwargs["text"]
        assert "bob@example.com" not in sent_text
        assert "b***@example.com" in sent_text
        assert "8.8.8.8" not in sent_text

    asyncio.run(run_test())


def test_export_data_and_privacy_commands(tmp_path: Path) -> None:
    async def run_test() -> None:
        db_path = tmp_path / "dialog_memory.sqlite3"
        memory = DialogMemory(db_path=db_path, ttl_seconds=7200)
        await memory.init_db()

        settings = Settings(
            telegram_bot_token=SecretStr("123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"),
            gemini_api_key=SecretStr("mock_key"),
            memory_ttl_seconds=7200,
        )

        def mock_t(key: str, **kwargs: object) -> str:
            return f"{key}:{kwargs}"

        # 1. Empty export
        msg = MagicMock()
        msg.from_user.id = 101
        msg.answer = AsyncMock()
        msg.answer_document = AsyncMock()

        await handle_export_data(msg, memory, settings, mock_t)
        msg.answer.assert_awaited_once()
        assert "bot.export_empty" in msg.answer.await_args.args[0]

        # 2. Populate turns for user 101 and user 202 (isolation check)
        await memory.add_turn(101, "user", "Hello")
        await memory.add_turn(101, "model", "Hi there!")
        await memory.add_turn(202, "user", "Other user secret")

        await handle_export_data(msg, memory, settings, mock_t)
        msg.answer_document.assert_awaited_once()
        doc = msg.answer_document.await_args.args[0]
        assert doc.filename == "my_data_101.json"
        exported = json.loads(doc.data.decode("utf-8"))
        assert exported["user_id"] == 101
        assert len(exported["conversation_turns"]) == 2
        assert all("Other user secret" not in t["content"] for t in exported["conversation_turns"])

        # 3. Privacy notice command
        msg2 = MagicMock()
        msg2.answer = AsyncMock()
        await handle_privacy(msg2, settings, mock_t)
        msg2.answer.assert_awaited_once()
        assert "bot.privacy_notice" in msg2.answer.await_args.args[0]
        assert "2" in msg2.answer.await_args.args[0]

    asyncio.run(run_test())


def test_audit_log_prune_old_logs(tmp_path: Path) -> None:
    async def run_test() -> None:
        db_path = tmp_path / "audit.sqlite3"
        store = AuditLogStore(db_path=db_path)
        await store.init_db()

        await store.log_event(1, "admin", "UPLOAD", "recent.md", 100, 2, "ok")

        # Insert a 400-day-old record directly
        old_ts = time.time() - (400 * 86400)
        async with aiosqlite.connect(db_path) as db:
            await db.execute(
                """
                INSERT INTO knowledge_audit_log (timestamp, user_id, username, action, file_name)
                VALUES (?, ?, ?, ?, ?)
                """,
                (old_ts, 1, "admin", "UPLOAD", "stale.md"),
            )
            await db.commit()

        deleted = await store.prune_old_logs(retention_days=365)
        assert deleted == 1
        remaining = await store.get_recent_logs(limit=10)
        assert len(remaining) == 1
        assert remaining[0]["file_name"] == "recent.md"

    asyncio.run(run_test())
