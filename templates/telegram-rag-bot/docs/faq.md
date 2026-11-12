# Frequently Asked Questions (FAQ)

## How does the voice note processing work?
When a user sends an audio or voice note in Telegram, the bot streams the raw audio bytes directly to Google GenAI (`gemini-3.5-flash-lite`). The model transcribes the content natively without requiring local FFmpeg installations or external Whisper services.

## Can I send video messages (circles)?
Yes. Telegram video notes (`video_note`) are processed as visual and audio multimodal inputs, allowing the bot to analyze both what you show and what you say.

## How do I change the interface language?
Use the `/lang` command to select your preferred interface language. The bot will save your preference and localize all buttons, status alerts, and notifications.

## How do I trigger knowledge base reindexing?
Administrators can run `/reindex` to reload, re-chunk, and re-embed all Markdown documents from the `docs/` folder without restarting the bot container.
