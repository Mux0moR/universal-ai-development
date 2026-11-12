"""Admin document management & interactive inline control panel."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from pathlib import Path
import re
from typing import Callable

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from src.config import Settings
from src.rag.retriever import WikiRetriever
from src.services.alert_service import send_admin_alert
from src.storage.audit_log import AuditLogStore

logger = logging.getLogger(__name__)

router = Router(name="admin_docs")

ALLOWED_DOC_EXTENSIONS = {".md", ".txt"}
SAFE_FILENAME_PATTERN = re.compile(r"[^a-zA-Z0-9_\-\.]")


def is_admin_or_admin_chat(message: Message | CallbackQuery, settings: Settings) -> bool:
    """Check if message/callback originates from designated admin chat or an admin user."""
    chat = message.message.chat if isinstance(message, CallbackQuery) and message.message else getattr(message, "chat", None)
    from_user = message.from_user

    if chat and settings.admin_chat_id and chat.id == settings.admin_chat_id:
        return True
    if from_user and from_user.id in settings.admin_ids:
        return True
    return False


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal and shell injection."""
    cleaned = Path(filename).name
    safe_name = SAFE_FILENAME_PATTERN.sub("_", cleaned).strip("._")
    if not safe_name:
        safe_name = "wiki_document.md"
    return safe_name


def get_admin_panel_markup(t: Callable[..., str]) -> InlineKeyboardMarkup:
    """Construct main admin dashboard inline keyboard."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t("admin.btn_wiki_articles"), callback_data="admin_docs"),
                InlineKeyboardButton(text=t("admin.btn_reindex"), callback_data="admin_reindex"),
            ],
            [
                InlineKeyboardButton(text=t("admin.btn_status"), callback_data="admin_status"),
                InlineKeyboardButton(text=t("admin.btn_audit_log"), callback_data="admin_audit"),
            ],
            [
                InlineKeyboardButton(text=t("admin.btn_upload_guide"), callback_data="admin_help_upload"),
                InlineKeyboardButton(text=t("admin.btn_close"), callback_data="admin_close"),
            ],
        ]
    )


def format_admin_panel_text(
    settings: Settings,
    retriever: WikiRetriever,
    user_name: str,
    t: Callable[..., str],
) -> str:
    """Render main admin dashboard text."""
    chunk_count = len(retriever.vector_store.records)
    docs_dir = settings.rag_docs_dir.resolve()
    file_count = len(list(docs_dir.glob("*.md")) + list(docs_dir.glob("*.txt"))) if docs_dir.is_dir() else 0

    return (
        f"{t('admin.panel_title')}\n\n"
        f"• *{t('admin.mode')}*: `{settings.bot_mode.upper()}`\n"
        f"• *{t('admin.model')}*: `{settings.gemini_model}`\n"
        f"• *{t('admin.wiki_articles')}*: `{file_count}` ({chunk_count} {t('admin.chunks')})\n"
        f"• *{t('admin.rag_threshold')}*: `{settings.rag_similarity_threshold}`\n"
        f"• *{t('admin.administrator')}*: {user_name}\n\n"
        f"{t('admin.choose_action')}"
    )


@router.message(Command("admin"))
async def handle_admin_panel(
    message: Message,
    settings: Settings,
    retriever: WikiRetriever,
    t: Callable[..., str],
) -> None:
    """Display interactive Admin Control Panel."""
    if not is_admin_or_admin_chat(message, settings):
        await message.answer(t("bot.access_denied"))
        return

    user_name = message.from_user.full_name if message.from_user else "Admin"
    text = format_admin_panel_text(settings, retriever, user_name, t)
    await message.answer(text, parse_mode="Markdown", reply_markup=get_admin_panel_markup(t))


@router.callback_query(F.data == "admin_panel")
async def handle_callback_admin_panel(
    callback: CallbackQuery,
    settings: Settings,
    retriever: WikiRetriever,
    t: Callable[..., str],
) -> None:
    if not is_admin_or_admin_chat(callback, settings):
        await callback.answer(t("bot.access_denied"), show_alert=True)
        return

    user_name = callback.from_user.full_name if callback.from_user else "Admin"
    text = format_admin_panel_text(settings, retriever, user_name, t)
    if callback.message:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=get_admin_panel_markup(t))
    await callback.answer()


@router.message(Command("docs"))
@router.message(Command("doc"))
async def handle_list_docs(
    message: Message,
    settings: Settings,
    retriever: WikiRetriever,
    t: Callable[..., str],
) -> None:
    """List all documents currently in the Wiki knowledge base with interactive buttons."""
    if not is_admin_or_admin_chat(message, settings):
        await message.answer(t("bot.access_denied"))
        return

    docs_dir = settings.rag_docs_dir.resolve()
    if not docs_dir.is_dir():
        await message.answer(t("admin.docs_dir_missing"))
        return

    md_files = sorted(docs_dir.glob("*.md")) + sorted(docs_dir.glob("*.txt"))
    if not md_files:
        await message.answer(t("admin.docs_empty"))
        return

    text_lines = [t("admin.docs_title")]
    keyboard_buttons = []

    for f in md_files:
        size_kb = f.stat().st_size / 1024
        text_lines.append(f"• `{f.name}` ({size_kb:.1f} KB)")
        keyboard_buttons.append(
            [
                InlineKeyboardButton(text=t("admin.btn_download", file=f.name), callback_data=f"get_doc:{f.name}"),
                InlineKeyboardButton(text=t("admin.btn_delete"), callback_data=f"del_doc:{f.name}"),
            ]
        )

    keyboard_buttons.append(
        [
            InlineKeyboardButton(text=t("admin.btn_reindex_all"), callback_data="admin_reindex"),
            InlineKeyboardButton(text=t("admin.btn_to_panel"), callback_data="admin_panel"),
        ]
    )

    markup = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    await message.answer("\n".join(text_lines), parse_mode="Markdown", reply_markup=markup)


@router.callback_query(F.data == "admin_docs")
async def handle_callback_admin_docs(
    callback: CallbackQuery,
    settings: Settings,
    retriever: WikiRetriever,
    t: Callable[..., str],
) -> None:
    if not is_admin_or_admin_chat(callback, settings):
        await callback.answer(t("bot.access_denied"), show_alert=True)
        return

    docs_dir = settings.rag_docs_dir.resolve()
    md_files = sorted(docs_dir.glob("*.md")) + sorted(docs_dir.glob("*.txt")) if docs_dir.is_dir() else []

    if not md_files:
        if callback.message:
            await callback.message.edit_text(
                t("admin.docs_empty"),
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[[InlineKeyboardButton(text=t("admin.btn_back"), callback_data="admin_panel")]]
                ),
            )
        await callback.answer()
        return

    text_lines = [t("admin.docs_title")]
    keyboard_buttons = []

    for f in md_files:
        size_kb = f.stat().st_size / 1024
        text_lines.append(f"• `{f.name}` ({size_kb:.1f} KB)")
        keyboard_buttons.append(
            [
                InlineKeyboardButton(text=t("admin.btn_download", file=f.name), callback_data=f"get_doc:{f.name}"),
                InlineKeyboardButton(text=t("admin.btn_delete"), callback_data=f"del_doc:{f.name}"),
            ]
        )

    keyboard_buttons.append(
        [
            InlineKeyboardButton(text=t("admin.btn_reindex_all"), callback_data="admin_reindex"),
            InlineKeyboardButton(text=t("admin.btn_to_panel"), callback_data="admin_panel"),
        ]
    )

    if callback.message:
        await callback.message.edit_text(
            "\n".join(text_lines),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard_buttons),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("get_doc:"))
async def handle_download_doc(
    callback: CallbackQuery,
    settings: Settings,
    bot: Bot,
    t: Callable[..., str],
) -> None:
    """Send requested document file directly to admin in chat."""
    if not is_admin_or_admin_chat(callback, settings):
        await callback.answer(t("bot.access_denied"), show_alert=True)
        return

    filename = callback.data.split(":", 1)[1]
    safe_name = sanitize_filename(filename)
    target_path = (settings.rag_docs_dir / safe_name).resolve()

    if target_path.is_file() and target_path.is_relative_to(settings.rag_docs_dir.resolve()):
        doc_file = FSInputFile(path=target_path, filename=safe_name)
        if callback.message:
            await callback.message.answer_document(
                document=doc_file,
                caption=f"📄 `{safe_name}`",
                parse_mode="Markdown",
            )
        await callback.answer(t("admin.file_sent"))
    else:
        await callback.answer(t("admin.file_not_found"), show_alert=True)


@router.callback_query(F.data.startswith("del_doc:"))
async def handle_delete_doc(
    callback: CallbackQuery,
    settings: Settings,
    retriever: WikiRetriever,
    bot: Bot,
    t: Callable[..., str],
    audit_store: AuditLogStore | None = None,
) -> None:
    """Handle interactive deletion of a Wiki document."""
    if not is_admin_or_admin_chat(callback, settings):
        await callback.answer(t("bot.access_denied"), show_alert=True)
        return

    filename = callback.data.split(":", 1)[1]
    safe_name = sanitize_filename(filename)
    target_path = (settings.rag_docs_dir / safe_name).resolve()

    if not target_path.is_relative_to(settings.rag_docs_dir.resolve()):
        await callback.answer(t("admin.invalid_path"), show_alert=True)
        return

    if target_path.is_file():
        target_path.unlink()
        new_count = await retriever.index_knowledge_base()
        user_mention = f"@{callback.from_user.username}" if callback.from_user and callback.from_user.username else str(callback.from_user.id if callback.from_user else 0)
        alert_msg = t("admin.alert_doc_deleted_body", file=safe_name, author=user_mention, chunks=new_count)
        await send_admin_alert(bot, settings, t("admin.alert_doc_deleted_title"), alert_msg, level="WARNING")

        if audit_store:
            user_id = callback.from_user.id if callback.from_user else 0
            await audit_store.log_event(
                user_id=user_id,
                username=user_mention,
                action="DELETE",
                file_name=safe_name,
                chunks_count=new_count,
            )

        await callback.answer(t("admin.file_deleted", file=safe_name))
        await handle_callback_admin_docs(callback, settings, retriever, t)
    else:
        await callback.answer(t("admin.file_not_found"), show_alert=True)


@router.callback_query(F.data == "admin_reindex")
async def handle_callback_reindex(
    callback: CallbackQuery,
    settings: Settings,
    retriever: WikiRetriever,
    bot: Bot,
    t: Callable[..., str],
    audit_store: AuditLogStore | None = None,
) -> None:
    if not is_admin_or_admin_chat(callback, settings):
        await callback.answer(t("bot.access_denied"), show_alert=True)
        return

    await callback.answer(t("admin.reindex_starting"))
    total_chunks = await retriever.index_knowledge_base()
    files_count = len({r.source for r in retriever.vector_store.records})

    user_mention = f"@{callback.from_user.username}" if callback.from_user and callback.from_user.username else "Admin"
    await send_admin_alert(
        bot,
        settings,
        t("admin.alert_reindex_title"),
        t("admin.alert_reindex_body", author=user_mention, chunks=total_chunks, files=files_count),
        level="INFO",
    )

    if audit_store:
        user_id = callback.from_user.id if callback.from_user else 0
        await audit_store.log_event(
            user_id=user_id,
            username=user_mention,
            action="REINDEX",
            chunks_count=total_chunks,
            details=f"{files_count} files",
        )

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("admin.btn_wiki_articles"), callback_data="admin_docs")],
            [InlineKeyboardButton(text=t("admin.btn_to_panel"), callback_data="admin_panel")],
        ]
    )
    if callback.message:
        await callback.message.edit_text(
            t("admin.reindex_completed", chunks=total_chunks, files=files_count),
            parse_mode="Markdown",
            reply_markup=markup,
        )


@router.callback_query(F.data == "admin_status")
async def handle_callback_status(
    callback: CallbackQuery,
    settings: Settings,
    retriever: WikiRetriever,
    t: Callable[..., str],
) -> None:
    if not is_admin_or_admin_chat(callback, settings):
        await callback.answer(t("bot.access_denied"), show_alert=True)
        return

    chunk_count = len(retriever.vector_store.records)
    chat_info = str(settings.admin_chat_id) if settings.admin_chat_id else t("admin.not_configured")
    status_text = (
        f"{t('admin.status_header')}"
        f"{t('admin.status_mode', mode=settings.bot_mode.upper())}"
        f"{t('admin.status_core')}"
        f"{t('admin.status_model', model=settings.gemini_model)}"
        f"{t('admin.status_search')}"
        f"{t('admin.status_chunks', chunks=chunk_count)}"
        f"{t('admin.status_threshold', threshold=settings.rag_similarity_threshold)}"
        f"{t('admin.status_hq', chat_id=chat_info)}"
        f"{t('admin.status_health')}"
    )
    markup = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t("admin.btn_back"), callback_data="admin_panel")]]
    )
    if callback.message:
        await callback.message.edit_text(status_text, parse_mode="Markdown", reply_markup=markup)
    await callback.answer()


@router.callback_query(F.data == "admin_audit")
async def handle_callback_audit(
    callback: CallbackQuery,
    settings: Settings,
    t: Callable[..., str],
    audit_store: AuditLogStore | None = None,
) -> None:
    if not is_admin_or_admin_chat(callback, settings):
        await callback.answer(t("bot.access_denied"), show_alert=True)
        return

    if not audit_store:
        if callback.message:
            await callback.message.edit_text(t("admin.audit_empty"))
        await callback.answer()
        return

    logs = await audit_store.get_recent_logs(limit=10)
    if not logs:
        text = f"{t('admin.audit_header')}{t('admin.audit_empty')}"
    else:
        text_lines = [t("admin.audit_header")]
        for item in logs:
            action = item.get("action", "UNKNOWN")
            user = item.get("username", "Unknown")
            ts = item.get("timestamp", 0.0)
            time_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%d.%m %H:%M")
            file_name = item.get("file_name") or "—"
            chunks = item.get("chunks_count", 0)
            size_kb = (item.get("file_size") or 0) / 1024
            details = item.get("details") or ""

            if action == "UPLOAD":
                text_lines.append(
                    t("admin.audit_item_upload", time=time_str, user=user, file=file_name, size=f"{size_kb:.1f}", chunks=chunks)
                )
            elif action == "DELETE":
                text_lines.append(
                    t("admin.audit_item_delete", time=time_str, user=user, file=file_name, chunks=chunks)
                )
            elif action == "REINDEX":
                text_lines.append(
                    t("admin.audit_item_reindex", time=time_str, user=user, chunks=chunks, details=details)
                )
            else:
                text_lines.append(f"• `{time_str}` — **{action}** by {user}\n")

        text = "".join(text_lines)

    markup = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t("admin.btn_back"), callback_data="admin_panel")]]
    )
    if callback.message:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=markup)
    await callback.answer()


@router.callback_query(F.data == "admin_help_upload")
async def handle_callback_help_upload(
    callback: CallbackQuery,
    t: Callable[..., str],
) -> None:
    text = t("admin.upload_guide_title")
    markup = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t("admin.btn_back"), callback_data="admin_panel")]]
    )
    if callback.message:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=markup)
    await callback.answer()


@router.callback_query(F.data == "admin_close")
async def handle_callback_close(callback: CallbackQuery) -> None:
    if callback.message:
        await callback.message.delete()
    await callback.answer()


@router.message(F.document)
async def handle_document_upload(
    message: Message,
    bot: Bot,
    settings: Settings,
    retriever: WikiRetriever,
    t: Callable[..., str],
    audit_store: AuditLogStore | None = None,
) -> None:
    """Receive, validate, store new Wiki documents, and auto-reindex knowledge base."""
    if not message.document:
        return

    if not is_admin_or_admin_chat(message, settings):
        return

    filename = message.document.file_name or "document.md"
    ext = Path(filename).suffix.lower()

    if ext not in ALLOWED_DOC_EXTENSIONS:
        await message.answer(
            t("admin.upload_unsupported"),
            parse_mode="Markdown",
        )
        return

    if message.document.file_size and message.document.file_size > settings.max_file_size_bytes:
        await message.answer(t("bot.file_too_large"))
        return

    status_msg = await message.answer(t("admin.upload_receiving"))

    safe_name = sanitize_filename(filename)
    target_path = (settings.rag_docs_dir / safe_name).resolve()
    docs_root = settings.rag_docs_dir.resolve()

    if not target_path.is_relative_to(docs_root):
        await status_msg.edit_text(t("admin.upload_security_err"))
        return

    docs_root.mkdir(parents=True, exist_ok=True)

    try:
        await bot.download(message.document.file_id, destination=target_path)
    except Exception as err:
        logger.error(f"Failed to download document {filename}: {err}")
        await status_msg.edit_text(t("bot.error_generic"))
        return

    await status_msg.edit_text(t("admin.upload_indexing", file=safe_name))
    total_chunks = await retriever.index_knowledge_base()
    files_count = len({r.source for r in retriever.vector_store.records})

    user_mention = f"@{message.from_user.username}" if (message.from_user and message.from_user.username) else "Admin"

    if audit_store:
        user_id = message.from_user.id if message.from_user else 0
        file_size = message.document.file_size or 0
        await audit_store.log_event(
            user_id=user_id,
            username=user_mention,
            action="UPLOAD",
            file_name=safe_name,
            file_size=file_size,
            chunks_count=total_chunks,
        )
    success_text = t(
        "admin.upload_success",
        file=safe_name,
        author=user_mention,
        chunks=total_chunks,
        files=files_count,
    )
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t("admin.btn_wiki_articles"), callback_data="admin_docs"),
                InlineKeyboardButton(text=t("admin.btn_to_panel"), callback_data="admin_panel"),
            ]
        ]
    )
    await status_msg.edit_text(success_text, parse_mode="Markdown", reply_markup=markup)

    if settings.admin_chat_id and message.chat.id != settings.admin_chat_id:
        await send_admin_alert(
            bot,
            settings,
            t("admin.alert_upload_title"),
            t("admin.alert_upload_body", author=user_mention, file=safe_name, chunks=total_chunks),
            level="SUCCESS",
        )
