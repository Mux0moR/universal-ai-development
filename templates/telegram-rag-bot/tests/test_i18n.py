"""Unit tests for internationalization (i18n) middleware and 7 locales support."""

from __future__ import annotations

import json
from pathlib import Path

from src.handlers.commands import LANGUAGE_NAMES
from src.middlewares.i18n import SUPPORTED_LOCALES, I18nMiddleware, set_user_locale


def test_supported_locales_structure() -> None:
    """Ensure exactly 7 locales are supported with English as default."""
    assert len(SUPPORTED_LOCALES) == 7
    assert "en" == SUPPORTED_LOCALES[0]
    assert "el" in SUPPORTED_LOCALES
    assert set(SUPPORTED_LOCALES) == {"en", "de", "fr", "fi", "ru", "ka", "el"}


def test_language_names_mapping() -> None:
    """Ensure all 7 locales have localized button descriptions in Telegram UI."""
    assert len(LANGUAGE_NAMES) == 7
    assert LANGUAGE_NAMES["el"] == "🇬🇷 Ελληνικά"
    assert LANGUAGE_NAMES["en"] == "🇬🇧 English"
    for code in SUPPORTED_LOCALES:
        assert code in LANGUAGE_NAMES
        assert len(LANGUAGE_NAMES[code]) > 0


def test_i18n_middleware_loading_and_greek_translations() -> None:
    """Ensure I18nMiddleware loads all 7 dictionaries without errors."""
    locales_dir = Path(__file__).resolve().parents[1] / "locales"
    middleware = I18nMiddleware(locales_dir=locales_dir, default_locale="en")

    # All 7 locales must have non-empty dictionaries
    for code in SUPPORTED_LOCALES:
        assert code in middleware.translations
        assert len(middleware.translations[code]) > 0

    # Verify Greek translations and interpolation
    welcome_text = middleware.get_text("el", "bot.welcome", name="Nikos")
    assert "Nikos" in welcome_text
    assert "Smart Bot" in welcome_text

    lang_changed = middleware.get_text("el", "bot.language_changed", lang="🇬🇷 Ελληνικά")
    assert "🇬🇷 Ελληνικά" in lang_changed

    panel_title = middleware.get_text("el", "admin.panel_title")
    assert "Πίνακας Ελέγχου" in panel_title

    # Verify fallback to English for unknown keys
    fallback_text = middleware.get_text("el", "non.existent.key")
    assert fallback_text == "non.existent.key"


def test_user_locale_preference() -> None:
    """Verify setting and rejecting user language preferences."""
    user_id = 987654321
    assert set_user_locale(user_id, "el") is True
    assert set_user_locale(user_id, "en") is True
    assert set_user_locale(user_id, "xx_invalid") is False
