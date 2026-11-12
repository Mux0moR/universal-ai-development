"""Unit tests for throttling and anti-flood middleware."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock

from aiogram.types import Chat, Message, User

from src.middlewares.throttling import ThrottlingMiddleware


def test_throttling_middleware() -> None:
    async def run_test() -> None:
        middleware = ThrottlingMiddleware(rate_limit_delay=0.1)
        handler = AsyncMock()

        user = User(id=77, is_bot=False, first_name="Speedy")
        chat = Chat(id=77, type="private")

        msg1 = Message(message_id=1, date=1000, chat=chat, from_user=user, text="Msg 1")
        msg2 = Message(message_id=2, date=1000, chat=chat, from_user=user, text="Msg 2")

        data: dict[str, object] = {}

        # First message should pass
        await middleware(handler, msg1, data)
        assert handler.call_count == 1

        # Second message sent immediately should be throttled
        await middleware(handler, msg2, data)
        assert handler.call_count == 1  # count remains 1

        # Wait for rate limit window to expire
        await asyncio.sleep(0.12)

        # Third message should pass
        msg3 = Message(message_id=3, date=1001, chat=chat, from_user=user, text="Msg 3")
        await middleware(handler, msg3, data)
        assert handler.call_count == 2

    asyncio.run(run_test())
