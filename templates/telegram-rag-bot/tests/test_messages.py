"""Unit tests for message routing and slash command filtering."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

from src.handlers.messages import handle_text_message


def test_slash_command_intercepted_without_calling_rag() -> None:
    async def run_test() -> None:
        message = MagicMock()
        message.text = "/unknown_command"
        message.from_user.id = 12345
        message.chat.id = 12345
        message.answer = AsyncMock()

        ai_service = MagicMock()
        ai_service.generate_rag_answer = AsyncMock()

        retriever = MagicMock()
        retriever.retrieve_context = AsyncMock()

        dialog_memory = MagicMock()
        dialog_memory.get_history = AsyncMock(return_value=[])
        dialog_memory.add_turn = AsyncMock()

        settings = MagicMock()
        settings.rag_similarity_threshold = 0.45

        def mock_t(key: str, **kwargs: object) -> str:
            if key == "bot.unknown_command":
                return f"Unknown command: {kwargs.get('command')}"
            return key

        await handle_text_message(
            message=message,
            ai_service=ai_service,
            retriever=retriever,
            dialog_memory=dialog_memory,
            settings=settings,
            t=mock_t,
        )

        # Must reply with unknown command warning
        message.answer.assert_awaited_once_with(
            "Unknown command: /unknown_command",
            parse_mode="Markdown",
        )

        # RAG service and retriever must NOT have been called
        ai_service.generate_rag_answer.assert_not_awaited()
        retriever.retrieve_context.assert_not_awaited()
        dialog_memory.add_turn.assert_not_awaited()

    asyncio.run(run_test())
