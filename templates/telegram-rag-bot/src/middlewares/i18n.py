"""Internationalization (i18n) middleware supporting 7 locales."""

from __future__ import annotations

import json
import logging
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User

logger = logging.getLogger(__name__)

SUPPORTED_LOCALES = ["en", "de", "fr", "fi", "ru", "ka", "el"]
USER_PREFERENCES: dict[int, str] = {}


class I18nMiddleware(BaseMiddleware):
    """Loads translations and injects t() helper function into handler data."""

    def __init__(self, locales_dir: Path, default_locale: str = "en") -> None:
        super().__init__()
        self.locales_dir = locales_dir
        self.default_locale = default_locale
        self.translations: dict[str, dict[str, Any]] = {}
        self.load_translations()

    def load_translations(self) -> None:
        for loc in SUPPORTED_LOCALES:
            path = self.locales_dir / loc / "common.json"
            if path.is_file():
                try:
                    with path.open(encoding="utf-8") as f:
                        self.translations[loc] = json.load(f)
                except Exception as err:
                    logger.error(f"Failed to load translation for {loc}: {err}")
            else:
                self.translations[loc] = {}

    def get_text(self, locale: str, key: str, **kwargs: Any) -> str:
        """Resolve dotted translation key for a given locale with fallback."""
        dict_data = self.translations.get(locale) or self.translations.get(self.default_locale, {})
        val: Any = dict_data
        for part in key.split("."):
            if isinstance(val, dict) and part in val:
                val = val[part]
            else:
                val = None
                break

        if val is None:
            # Try default locale fallback
            val = self.translations.get(self.default_locale, {})
            for part in key.split("."):
                if isinstance(val, dict) and part in val:
                    val = val[part]
                else:
                    return key

        if isinstance(val, str):
            try:
                return val.format(**kwargs)
            except Exception:
                return val
        return str(val)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        locale = self.default_locale

        if user:
            # Check user manual preference first
            if user.id in USER_PREFERENCES:
                locale = USER_PREFERENCES[user.id]
            elif user.language_code and user.language_code[:2] in SUPPORTED_LOCALES:
                locale = user.language_code[:2]

        def translate(key: str, **kwargs: Any) -> str:
            return self.get_text(locale, key, **kwargs)

        data["t"] = translate
        data["locale"] = locale
        return await handler(event, data)


def set_user_locale(user_id: int, locale: str) -> bool:
    """Store explicit user language preference."""
    if locale in SUPPORTED_LOCALES:
        USER_PREFERENCES[user_id] = locale
        return True
    return False
