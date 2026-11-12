# System Architecture

## Core Technologies
- **Framework**: `aiogram 3.x` with asynchronous event dispatching.
- **LLM**: Google GenAI SDK using `gemini-3.5-flash-lite`.
- **RAG Engine**: Semantic markdown chunking with vector embeddings (`gemini-embedding-001`).
- **Memory**: Persistent asynchronous SQLite storage (`aiosqlite`) with sliding window pruning.
- **Debounce Middleware**: Async task queuing that buffers successive user messages before dispatching to the LLM.

## Security & Compliance
- Environment variables validated by `pydantic-settings`.
- Strict zero-trust input validation.
- Containerized under unprivileged non-root user `appuser`.
