"""Throttling and anti-flood middleware to protect LLM API quotas."""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

logger = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    """Enforces minimum time intervals between requests per user."""

    def __init__(self, rate_limit_delay: float = 1.0) -> None:
        super().__init__()
        self.rate_limit_delay = rate_limit_delay
        self.user_timestamps: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or not event.from_user:
            return await handler(event, data)

        user_id = event.from_user.id
        now = time.time()
        last_time = self.user_timestamps.get(user_id, 0.0)

        if now - last_time < self.rate_limit_delay:
            # Drop flood attempt and inform user if bot is available
            t: Callable[..., str] | None = data.get("t")
            msg_text = t("bot.rate_limit") if t else "⏳ Please wait a moment before sending another message."
            try:
                if getattr(event, "bot", None):
                    await event.answer(msg_text)
            except Exception:
                pass
            return None

        self.user_timestamps[user_id] = now
        return await handler(event, data)
