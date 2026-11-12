"""Unit tests for configuration and secret management."""

from __future__ import annotations

import pytest
from pydantic import SecretStr

from src.config import Settings


def test_settings_defaults() -> None:
    settings = Settings()
    assert settings.gemini_model == "gemini-3.5-flash-lite"
    assert settings.debounce_delay == 1.5
    assert settings.memory_ttl_seconds == 7200
    assert settings.default_locale == "en"
    assert settings.bot_mode == "polling"
    assert settings.rag_similarity_threshold == 0.45


def test_secret_str_masking() -> None:
    settings = Settings(bot_token=SecretStr("super_secret_token_12345"))
    # Verify string representation does not leak secret
    assert "super_secret_token_12345" not in str(settings)
    assert "super_secret_token_12345" not in repr(settings)
    assert settings.bot_token.get_secret_value() == "super_secret_token_12345"


def test_admin_ids_parsing() -> None:
    settings = Settings(admin_user_ids_raw="12345, 67890, invalid, 111")
    assert settings.admin_ids == {12345, 67890, 111}
