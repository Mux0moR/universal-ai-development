"""Google GenAI service for multimodal LLM reasoning, voice/video transcription, and embeddings."""

from __future__ import annotations

import logging
from typing import Any

from google import genai
from google.genai import types

from src.config import Settings, get_settings

logger = logging.getLogger(__name__)


class AIService:
    """Encapsulates interaction with Google GenAI SDK."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        api_key = self.settings.gemini_api_key.get_secret_value()
        self.is_mock = "mock" in api_key.lower() or not api_key

        if not self.is_mock:
            self.client = genai.Client(api_key=api_key)
        else:
            self.client = None
            logger.warning("AIService initialized in MOCK mode (no live Gemini API calls).")

    async def generate_rag_answer(
        self,
        user_query: str,
        context_chunks: list[dict[str, Any]],
        dialog_history: list[dict[str, str]],
    ) -> str:
        """Generate grounded answer using Wiki RAG context and dialog history."""
        if self.is_mock or not self.client:
            citations = ", ".join(c.get("title", "Doc") for c in context_chunks) or "General Knowledge"
            return (
                f"[MOCK GEMINI RESPONSE] Answer to query '{user_query}' "
                f"based on context [{citations}]."
            )

        # Build system instruction and context
        context_text = "\n\n".join(
            f"--- Document: {c.get('source')} (Section: {c.get('title')}) ---\n{c.get('content')}"
            for c in context_chunks
        )

        system_instruction = (
            "You are Smart Bot, an accurate and helpful assistant. "
            "Answer user questions clearly based on the provided Wiki knowledge base context. "
            "If the answer cannot be found in the context, state it honestly and provide helpful general guidance. "
            "Always maintain the conversational language used by the user. "
            "Format your answers cleanly: use bullet points (•) and bold titles for lists, and inline code for filenames, commands, or technical terms."
        )

        history_formatted = "\n".join(
            f"{turn['role'].upper()}: {turn['content']}"
            for turn in dialog_history
        )

        full_prompt = (
            f"WIKI KNOWLEDGE BASE CONTEXT:\n{context_text}\n\n"
            f"RECENT DIALOG HISTORY:\n{history_formatted}\n\n"
            f"USER QUERY: {user_query}"
        )

        response = await self.client.aio.models.generate_content(
            model=self.settings.gemini_model,
            contents=full_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.3,
            ),
        )
        return response.text or "I could not generate an answer."

    async def transcribe_multimodal_bytes(
        self,
        data: bytes,
        mime_type: str,
        user_prompt: str = (
            "Transcribe the spoken speech in this media word-for-word. "
            "Do not describe visual elements, scenery, or people. "
            "Do not add commentary or introductory prefixes. "
            "Output ONLY the exact spoken text."
        ),
    ) -> str:
        """Transcribe and understand audio/video notes natively via Google GenAI."""
        if self.is_mock or not self.client:
            return f"[MOCK TRANSCRIPTION] Transcribed audio/video stream ({len(data)} bytes, mime={mime_type})."

        media_part = types.Part.from_bytes(data=data, mime_type=mime_type)

        response = await self.client.aio.models.generate_content(
            model=self.settings.gemini_model,
            contents=[media_part, user_prompt],
            config=types.GenerateContentConfig(
                temperature=0.0,
            ),
        )
        return (response.text or "").strip()

    async def generate_embedding(self, text: str) -> list[float]:
        """Generate text embedding vector for semantic search."""
        if self.is_mock or not self.client:
            # Deterministic pseudo-embedding for testing
            import hashlib
            seed = int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)
            import random
            rng = random.Random(seed)
            return [rng.uniform(-1.0, 1.0) for _ in range(64)]

        result = await self.client.aio.models.embed_content(
            model=self.settings.gemini_embedding_model,
            contents=text,
        )
        if hasattr(result, "embeddings") and result.embeddings:
            return list(result.embeddings[0].values)
        if hasattr(result, "embedding") and result.embedding:
            return list(result.embedding.values)
        return []
