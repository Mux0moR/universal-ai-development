"""Message debounce accumulator middleware for aiogram 3.x."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

logger = logging.getLogger(__name__)


class DebounceMiddleware(BaseMiddleware):
    """Accumulates rapid consecutive text messages from the same user into a single batch."""

    def __init__(self, delay: float = 1.5) -> None:
        super().__init__()
        self.delay = delay
        self.user_buffers: dict[int, list[str]] = {}
        self.user_tasks: dict[int, asyncio.Task[Any]] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or not event.from_user or not event.text:
            return await handler(event, data)

        # Do not debounce commands
        if event.text.startswith("/"):
            return await handler(event, data)

        user_id = event.from_user.id
        text = event.text.strip()

        # Trigger instant typing action for immediate visual feedback
        try:
            if event.bot:
                await event.bot.send_chat_action(chat_id=event.chat.id, action="typing")
        except Exception:
            pass

        if user_id not in self.user_buffers:
            self.user_buffers[user_id] = []

        self.user_buffers[user_id].append(text)

        # Cancel previous pending timer task if active
        if user_id in self.user_tasks and not self.user_tasks[user_id].done():
            self.user_tasks[user_id].cancel()

        # Define timer execution
        async def delayed_execution() -> None:
            try:
                await asyncio.sleep(self.delay)
                buffered_messages = self.user_buffers.pop(user_id, [])
                combined_text = "\n".join(buffered_messages)
                data["debounced_text"] = combined_text
                await handler(event, data)
            except asyncio.CancelledError:
                pass
            finally:
                self.user_tasks.pop(user_id, None)

        task = asyncio.create_task(delayed_execution())
        self.user_tasks[user_id] = task
        return None
