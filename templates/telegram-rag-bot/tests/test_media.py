"""Unit tests for multimodal media handlers (voice and video notes)."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

from src.handlers.media import (
    VIDEO_NOTE_STT_PROMPT,
    VOICE_NOTE_STT_PROMPT,
    handle_video_note_message,
    handle_voice_message,
)


def test_video_note_speech_only_transcription() -> None:
    async def run_test() -> None:
        message = MagicMock()
        message.video_note.file_id = "test_file_id"
        message.video_note.file_size = 1024
        message.from_user.id = 12345
        message.chat.id = 12345

        status_msg = MagicMock()
        status_msg.edit_text = AsyncMock()
        message.answer = AsyncMock(return_value=status_msg)

        bot = MagicMock()
        bot.send_chat_action = AsyncMock()

        async def fake_download(file_id: str, destination: object) -> None:
            if hasattr(destination, "write"):
                destination.write(b"fake_video_bytes")

        bot.download = AsyncMock(side_effect=fake_download)

        ai_service = MagicMock()
        ai_service.transcribe_multimodal_bytes = AsyncMock(return_value="Привет! Расскажи как ты работаешь?")
        ai_service.generate_rag_answer = AsyncMock(return_value="Я работаю на базе Wiki.")

        retriever = MagicMock()
        retriever.retrieve_context = AsyncMock(return_value=[])

        dialog_memory = MagicMock()
        dialog_memory.get_history = AsyncMock(return_value=[])
        dialog_memory.add_turn = AsyncMock()

        settings = MagicMock()
        settings.max_file_size_bytes = 20 * 1024 * 1024
        settings.rag_similarity_threshold = 0.45

        def mock_t(key: str, **kwargs: object) -> str:
            if key == "bot.video_transcribed":
                return f"Transcribed: {kwargs.get('text')}\nAnswer: {kwargs.get('answer')}"
            return key

        await handle_video_note_message(
            message=message,
            bot=bot,
            ai_service=ai_service,
            retriever=retriever,
            dialog_memory=dialog_memory,
            settings=settings,
            t=mock_t,
        )

        # Check that transcribe_multimodal_bytes was called with VIDEO_NOTE_STT_PROMPT
        ai_service.transcribe_multimodal_bytes.assert_awaited_once_with(
            data=b"fake_video_bytes",
            mime_type="video/mp4",
            user_prompt=VIDEO_NOTE_STT_PROMPT,
        )

        # Check that answer was delivered directly via message.answer in HTML mode
        message.answer.assert_awaited_once_with(
            "Transcribed: Привет! Расскажи как ты работаешь?\nAnswer: Я работаю на базе Wiki.",
            parse_mode="HTML",
        )

    asyncio.run(run_test())


def test_video_note_silent_no_speech() -> None:
    async def run_test() -> None:
        message = MagicMock()
        message.video_note.file_id = "test_file_id"
        message.video_note.file_size = 1024
        message.from_user.id = 12345
        message.chat.id = 12345

        status_msg = MagicMock()
        status_msg.edit_text = AsyncMock()
        message.answer = AsyncMock(return_value=status_msg)

        bot = MagicMock()
        bot.send_chat_action = AsyncMock()

        async def fake_download(file_id: str, destination: object) -> None:
            if hasattr(destination, "write"):
                destination.write(b"fake_video_bytes")

        bot.download = AsyncMock(side_effect=fake_download)

        ai_service = MagicMock()
        ai_service.transcribe_multimodal_bytes = AsyncMock(return_value="   ")
        ai_service.generate_rag_answer = AsyncMock()

        retriever = MagicMock()
        dialog_memory = MagicMock()
        settings = MagicMock()
        settings.max_file_size_bytes = 20 * 1024 * 1024

        def mock_t(key: str, **kwargs: object) -> str:
            return key

        await handle_video_note_message(
            message=message,
            bot=bot,
            ai_service=ai_service,
            retriever=retriever,
            dialog_memory=dialog_memory,
            settings=settings,
            t=mock_t,
        )

        message.answer.assert_awaited_once_with("bot.no_speech_detected")
        ai_service.generate_rag_answer.assert_not_awaited()

    asyncio.run(run_test())
