"""Alerting and incident notification service for admin group."""

from __future__ import annotations

import logging
from typing import Any

from aiogram import Bot

from src.config import Settings
from src.utils.pii_sanitizer import mask_pii

logger = logging.getLogger(__name__)

LEVEL_EMOJIS = {
    "INFO": "ℹ️",
    "SUCCESS": "✅",
    "WARNING": "⚠️",
    "ERROR": "🚨",
    "STARTUP": "🚀",
}


async def send_admin_alert(
    bot: Bot,
    settings: Settings,
    title: str,
    text: str,
    level: str = "INFO",
) -> bool:
    """Send a formatted notification or error alert to the configured admin chat."""
    if not settings.admin_chat_id:
        return False

    emoji = LEVEL_EMOJIS.get(level.upper(), "📢")
    safe_text = mask_pii(text) if settings.pii_redact_logs else text
    formatted_message = f"{emoji} *{title}*\n\n{safe_text}"

    try:
        await bot.send_message(
            chat_id=settings.admin_chat_id,
            text=formatted_message,
            parse_mode="Markdown",
        )
        return True
    except Exception as err:
        logger.error(f"Failed to deliver admin alert to chat {settings.admin_chat_id}: {err}")
        return False
