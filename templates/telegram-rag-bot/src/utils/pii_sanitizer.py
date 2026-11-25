"""PII sanitization utilities for logs, alerts, and optional LLM prompt masking."""

from __future__ import annotations

import logging
import re

EMAIL_RE = re.compile(r"\b([a-zA-Z0-9._%+-])[a-zA-Z0-9._%+-]*@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{2,4}(?:[\s.-]?\d{2,4})?(?!\d)")
CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
SECRET_RE = re.compile(r"\b(?:AIza[0-9A-Za-z\-_]{35}|sk-[a-zA-Z0-9]{20,}|ghp_[a-zA-Z0-9]{36})\b")


def mask_pii(text: str) -> str:
    """Redact common PII patterns (emails, phones, cards, IPs, tokens) from text."""
    if not text:
        return text

    masked = SECRET_RE.sub("[REDACTED_TOKEN]", text)
    masked = EMAIL_RE.sub(r"\1***@\2", masked)
    masked = CARD_RE.sub("[REDACTED_CARD]", masked)
    masked = PHONE_RE.sub(
        lambda m: "[REDACTED_PHONE]" if sum(ch.isdigit() for ch in m.group(0)) >= 7 else m.group(0),
        masked,
    )
    masked = IPV4_RE.sub("[REDACTED_IP]", masked)
    return masked


class PIIRedactingFilter(logging.Filter):
    """Logging filter that strips PII patterns from log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = mask_pii(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    mask_pii(arg) if isinstance(arg, str) else arg for arg in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: (mask_pii(v) if isinstance(v, str) else v)
                    for k, v in record.args.items()
                }
        return True
