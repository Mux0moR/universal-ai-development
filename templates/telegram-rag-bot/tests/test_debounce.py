"""Unit tests for debounce message accumulator middleware."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock

from aiogram.types import Chat, Message, User

from src.middlewares.debounce import DebounceMiddleware


def test_debounce_accumulates_rapid_messages() -> None:
    async def run_test() -> None:
        middleware = DebounceMiddleware(delay=0.1)
        handler = AsyncMock()

        user = User(id=42, is_bot=False, first_name="Test")
        chat = Chat(id=42, type="private")

        msg1 = Message(message_id=1, date=1000, chat=chat, from_user=user, text="First part")
        msg2 = Message(message_id=2, date=1001, chat=chat, from_user=user, text="Second part")

        data: dict[str, object] = {}

        # Send first message (starts timer)
        await middleware(handler, msg1, data)
        # Send second message immediately
        await middleware(handler, msg2, data)

        # Handler should not have been called immediately
        handler.assert_not_called()

        # Wait for debounce timer to fire
        await asyncio.sleep(0.15)

        # Handler should be called once with combined text
        handler.assert_called_once()
        call_event, call_data = handler.call_args.args
        assert "debounced_text" in call_data
        assert call_data["debounced_text"] == "First part\nSecond part"

    asyncio.run(run_test())
