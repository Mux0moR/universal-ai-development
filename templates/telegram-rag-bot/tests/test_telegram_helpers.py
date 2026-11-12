"""Unit tests for Telegram message splitting utilities."""

from __future__ import annotations

from src.utils.telegram_helpers import split_message_text


def test_short_message_not_split() -> None:
    text = "Hello world! This is a short message."
    chunks = split_message_text(text)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_long_message_split_cleanly() -> None:
    paragraph = "A" * 2500
    long_text = f"{paragraph}\n\n{paragraph}"
    chunks = split_message_text(long_text, max_chars=3000)
    assert len(chunks) == 2
    assert chunks[0] == paragraph
    assert chunks[1] == paragraph
