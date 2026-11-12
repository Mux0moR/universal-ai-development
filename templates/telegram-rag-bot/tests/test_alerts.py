"""Unit tests for alert service."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock

from src.config import Settings
from src.services.alert_service import send_admin_alert


def test_send_admin_alert_disabled_when_chat_id_none() -> None:
    async def run_test() -> None:
        bot = AsyncMock()
        settings = Settings(admin_chat_id=None)
        delivered = await send_admin_alert(bot, settings, "Test", "Message")
        assert delivered is False
        bot.send_message.assert_not_called()

    asyncio.run(run_test())


def test_send_admin_alert_delivered_when_configured() -> None:
    async def run_test() -> None:
        bot = AsyncMock()
        settings = Settings(admin_chat_id=-1009999999)
        delivered = await send_admin_alert(bot, settings, "System Alert", "All good", level="STARTUP")
        assert delivered is True
        bot.send_message.assert_called_once()
        args, kwargs = bot.send_message.call_args
        assert kwargs["chat_id"] == -1009999999
        assert "🚀 *System Alert*" in kwargs["text"]

    asyncio.run(run_test())
