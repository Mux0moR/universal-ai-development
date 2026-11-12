"""Telegram helper utilities for safe message chunking and delivery."""

from __future__ import annotations

import logging
from typing import Any

from aiogram.types import Message

logger = logging.getLogger(__name__)

TELEGRAM_MAX_MESSAGE_LENGTH = 4096
SAFE_CHUNK_SIZE = 4000


def split_message_text(text: str, max_chars: int = SAFE_CHUNK_SIZE) -> list[str]:
    """Split long text into safe-sized chunks without breaking paragraphs or words."""
    if len(text) <= max_chars:
        return [text]

    chunks: list[str] = []
    current_chunk: list[str] = []
    current_length = 0

    lines = text.split("\n")
    for line in lines:
        line_len = len(line) + 1  # count newline
        if current_length + line_len <= max_chars:
            current_chunk.append(line)
            current_length += line_len
        else:
            if current_chunk:
                cleaned = "\n".join(current_chunk).strip()
                if cleaned:
                    chunks.append(cleaned)
                current_chunk = []
                current_length = 0

            # If a single line itself exceeds max_chars, split by words or slices
            if len(line) > max_chars:
                words = line.split(" ")
                word_chunk: list[str] = []
                word_len = 0
                for w in words:
                    if word_len + len(w) + 1 <= max_chars:
                        word_chunk.append(w)
                        word_len += len(w) + 1
                    else:
                        if word_chunk:
                            chunks.append(" ".join(word_chunk))
                        word_chunk = [w]
                        word_len = len(w) + 1
                if word_chunk:
                    current_chunk.append(" ".join(word_chunk))
                    current_length = len(" ".join(word_chunk)) + 1
            else:
                current_chunk.append(line)
                current_length = line_len

    if current_chunk:
        cleaned = "\n".join(current_chunk).strip()
        if cleaned:
            chunks.append(cleaned)

    return chunks


async def answer_in_chunks(
    message: Message,
    text: str,
    **kwargs: Any,
) -> list[Message]:
    """Send text in chunks if it exceeds Telegram maximum length."""
    chunks = split_message_text(text)
    sent_messages: list[Message] = []
    for chunk in chunks:
        sent = await message.answer(chunk, **kwargs)
        sent_messages.append(sent)
    return sent_messages
