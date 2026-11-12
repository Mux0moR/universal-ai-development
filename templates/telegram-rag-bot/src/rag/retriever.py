"""High-level Wiki RAG retrieval orchestrator."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from src.rag.markdown_parser import load_markdown_directory
from src.rag.vector_store import VectorRecord, VectorStore
from src.services.ai_service import AIService

logger = logging.getLogger(__name__)


class WikiRetriever:
    """Manages indexing of Wiki documents and semantic retrieval."""

    def __init__(
        self,
        docs_dir: Path,
        storage_file: Path,
        ai_service: AIService,
    ) -> None:
        self.docs_dir = docs_dir
        self.vector_store = VectorStore(persistence_file=storage_file)
        self.ai_service = ai_service

    async def index_knowledge_base(self) -> int:
        """Parse all markdown files in docs_dir, compute embeddings, and persist to store."""
        logger.info(f"Indexing Wiki knowledge base from: {self.docs_dir}")
        chunks = load_markdown_directory(self.docs_dir)
        if not chunks:
            logger.warning(f"No markdown chunks found in {self.docs_dir}")
            return 0

        self.vector_store.clear()
        for chunk in chunks:
            text_to_embed = f"{chunk.title}\n{chunk.content}"
            embedding = await self.ai_service.generate_embedding(text_to_embed)
            record = VectorRecord(
                chunk_id=chunk.chunk_id,
                source=chunk.source,
                title=chunk.title,
                content=chunk.content,
                embedding=embedding,
            )
            self.vector_store.add_record(record)

        self.vector_store.save()
        logger.info(f"Successfully indexed {len(chunks)} chunks.")
        return len(chunks)

    async def retrieve_context(
        self,
        query: str,
        top_k: int = 3,
        min_threshold: float = 0.45,
    ) -> list[dict[str, Any]]:
        """Retrieve top relevant chunks for a user query matching similarity threshold."""
        if not self.vector_store.records:
            # Attempt auto-indexing if store is empty
            await self.index_knowledge_base()

        if not self.vector_store.records:
            return []

        query_vector = await self.ai_service.generate_embedding(query)
        results = self.vector_store.search(
            query_vector,
            top_k=top_k,
            min_threshold=min_threshold,
        )

        context_chunks: list[dict[str, Any]] = []
        for record, score in results:
            context_chunks.append(
                {
                    "source": record.source,
                    "title": record.title,
                    "content": record.content,
                    "score": score,
                }
            )
        return context_chunks
