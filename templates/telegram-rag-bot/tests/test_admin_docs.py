"""Unit tests for admin document sanitization and authorization."""

from __future__ import annotations

from unittest.mock import MagicMock

from src.config import Settings
from src.handlers.admin_docs import is_admin_or_admin_chat, sanitize_filename


def test_sanitize_filename_prevents_path_traversal() -> None:
    # Traversal attempts
    assert sanitize_filename("../../../../etc/shadow") == "shadow"
    assert sanitize_filename("..\\..\\windows\\system32.dll") == "windows_system32.dll"
    assert sanitize_filename("safe_manual-v1.0.md") == "safe_manual-v1.0.md"
    assert sanitize_filename("my document (1).txt") == "my_document__1_.txt"
    assert sanitize_filename("") == "wiki_document.md"


def test_is_admin_or_admin_chat() -> None:
    settings = Settings(
        admin_chat_id=-1001234567890,
        admin_user_ids_raw="555, 777",
    )

    # 1. Message from admin group
    msg_group = MagicMock()
    msg_group.chat.id = -1001234567890
    msg_group.from_user.id = 999  # non-admin user inside admin group
    assert is_admin_or_admin_chat(msg_group, settings) is True

    # 2. Message from admin user in private chat
    msg_private = MagicMock()
    msg_private.chat.id = 555
    msg_private.from_user.id = 555
    assert is_admin_or_admin_chat(msg_private, settings) is True

    # 3. Message from random user in private chat
    msg_random = MagicMock()
    msg_random.chat.id = 999
    msg_random.from_user.id = 999
    assert is_admin_or_admin_chat(msg_random, settings) is False


def test_admin_panel_localization() -> None:
    from src.handlers.admin_docs import format_admin_panel_text, get_admin_panel_markup

    settings = Settings()
    retriever = MagicMock()
    retriever.vector_store.records = []

    translations = {
        "admin.panel_title": "Panneau Admin",
        "admin.mode": "Mode",
        "admin.model": "Modèle",
        "admin.wiki_articles": "Articles Wiki",
        "admin.chunks": "sections",
        "admin.rag_threshold": "Seuil RAG",
        "admin.administrator": "Administrateur",
        "admin.choose_action": "Choisissez une action",
        "admin.btn_wiki_articles": "Articles",
        "admin.btn_reindex": "Réindexer",
        "admin.btn_status": "Statut",
        "admin.btn_audit_log": "Journal",
        "admin.btn_upload_guide": "Guide",
        "admin.btn_close": "Fermer",
    }

    def mock_t(key: str, **kwargs: object) -> str:
        return translations.get(key, key)

    panel_text = format_admin_panel_text(settings, retriever, "Chef", mock_t)
    assert "Panneau Admin" in panel_text
    assert "*Administrateur*: Chef" in panel_text

    markup = get_admin_panel_markup(mock_t)
    btn_texts = [btn.text for row in markup.inline_keyboard for btn in row]
    assert "Articles" in btn_texts
    assert "Réindexer" in btn_texts
    assert "Journal" in btn_texts
    assert "Fermer" in btn_texts
