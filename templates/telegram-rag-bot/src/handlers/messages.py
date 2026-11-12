"""Text message handler powered by Wiki RAG and dialog memory."""

from __future__ import annotations

from typing import Any, Callable

from aiogram import F, Router
from aiogram.types import Message
from aiogram.utils.chat_action import ChatActionSender

from src.config import Settings
from src.rag.retriever import WikiRetriever
from src.services.ai_service import AIService
from src.storage.dialog_memory import DialogMemory
from src.utils.telegram_helpers import answer_in_chunks

router = Router(name="messages")


@router.message(F.text)
async def handle_text_message(
    message: Message,
    ai_service: AIService,
    retriever: WikiRetriever,
    dialog_memory: DialogMemory,
    settings: Settings,
    t: Callable[..., str],
    debounced_text: str | None = None,
) -> None:
    if not message.from_user:
        return

    # Use aggregated debounced text if available; otherwise raw text
    user_query = debounced_text or message.text or ""
    if not user_query.strip():
        return

    # Guard against unhandled slash commands falling through to RAG LLM
    if user_query.strip().startswith("/"):
        cmd_name = user_query.strip().split()[0]
        await message.answer(
            t("bot.unknown_command", command=cmd_name),
            parse_mode="Markdown",
        )
        return

    user_id = message.from_user.id

    if message.bot:
        async with ChatActionSender.typing(
            chat_id=message.chat.id,
            bot=message.bot,
            interval=4.0,
            initial_sleep=0.0,
        ):
            # 1. Retrieve RAG context with minimum similarity threshold
            context_chunks = await retriever.retrieve_context(
                user_query,
                top_k=3,
                min_threshold=settings.rag_similarity_threshold,
            )

            # 2. Retrieve recent dialog history
            history = await dialog_memory.get_history(user_id, limit=6)

            # 3. Generate grounded answer
            answer = await ai_service.generate_rag_answer(
                user_query=user_query,
                context_chunks=context_chunks,
                dialog_history=history,
            )

            # 4. Save turns to dialog memory
            await dialog_memory.add_turn(user_id, "user", user_query)
            await dialog_memory.add_turn(user_id, "model", answer)

            # 5. Format response with citations
            response_lines = [answer]
            if context_chunks:
                top_citation = context_chunks[0]
                citation_text = t(
                    "bot.rag_source",
                    source=top_citation.get("source", "Wiki"),
                    section=top_citation.get("title", "Section"),
                )
                response_lines.append(f"\n\n{citation_text}")

            full_response = "".join(response_lines)
            await answer_in_chunks(message, full_response, parse_mode="HTML")
