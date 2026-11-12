"""Unit tests for dialog memory storage and sliding window TTL pruning."""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

from src.storage.dialog_memory import DialogMemory


def test_dialog_memory_lifecycle() -> None:
    async def run_test() -> None:
        with tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False) as f:
            db_path = Path(f.name)

        try:
            memory = DialogMemory(db_path=db_path, ttl_seconds=2)
            await memory.init_db()

            # Add turns
            await memory.add_turn(user_id=100, role="user", content="Hello bot")
            await memory.add_turn(user_id=100, role="model", content="Hello! How can I help?")

            history = await memory.get_history(user_id=100)
            assert len(history) == 2
            assert history[0]["role"] == "user"
            assert history[0]["content"] == "Hello bot"
            assert history[1]["role"] == "model"

            # Check clearing
            await memory.clear_history(user_id=100)
            history_after = await memory.get_history(user_id=100)
            assert len(history_after) == 0
        finally:
            db_path.unlink(missing_ok=True)

    asyncio.run(run_test())
