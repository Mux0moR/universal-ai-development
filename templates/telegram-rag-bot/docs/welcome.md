# Welcome to Smart Bot Knowledge Base

## Overview
Smart Bot is an intelligent, multimodal Telegram assistant engineered for high-concurrency enterprise and personal productivity workflows.

## Key Capabilities
- **Wiki-First RAG**: The bot grounds its answers strictly on verified documentation stored in the `docs/` repository.
- **Multimodal Understanding**: Accepts text, voice notes, and circular video notes directly.
- **Message Debounce**: Groups sequential user messages arriving within 1.5 seconds to preserve full conversational context.
- **Sliding Dialog Memory**: Retains conversation history per user with automatic TTL cleanup after 2 hours of inactivity.
- **Multilingual Support**: Supports 7 languages: English (default), German, French, Finnish, Russian, Georgian, and Greek.
