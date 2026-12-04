"""Unit tests for the Google ADK ai-agent blueprint."""

from __future__ import annotations

import sys
from pathlib import Path

AGENT_ROOT = Path(__file__).resolve().parents[1]
if str(AGENT_ROOT) not in sys.path:
    sys.path.insert(0, str(AGENT_ROOT))

from app.agent import (  # noqa: E402
    _INTENT_LEDGER,
    check_service_health,
    execute_idempotent_action,
    guardrail_before_tool,
    root_agent,
)


def test_root_agent_configuration() -> None:
    """Verify root_agent uses modern Gemini 4 baseline and registers tools + guardrails."""
    assert root_agent.name == "enterprise_assistant"
    assert root_agent.model == "gemini-4-hydrogen"
    assert len(root_agent.tools) == 2
    assert root_agent.before_tool_callback is guardrail_before_tool


def test_check_service_health_and_idempotent_tool() -> None:
    """Verify Two-Phase Intent idempotency and dry-run safety."""
    _INTENT_LEDGER.clear()

    health = check_service_health("rag_indexer")
    assert health == {"status": "healthy", "service": "rag_indexer"}
    assert check_service_health("   ")["status"] == "error"

    dry = execute_idempotent_action("act_1", "order_42", dry_run=True)
    assert dry["status"] == "dry_run_ok"
    assert "act_1" not in _INTENT_LEDGER

    first = execute_idempotent_action("act_1", "order_42", dry_run=False)
    assert first["status"] == "committed"
    assert first["idempotent_replay"] is False
    assert _INTENT_LEDGER["act_1"] == "COMMITTED"

    replay = execute_idempotent_action("act_1", "order_42", dry_run=False)
    assert replay["status"] == "already_committed"
    assert replay["idempotent_replay"] is True


def test_guardrail_before_tool_blocks_path_traversal() -> None:
    """Verify before_tool_callback rejects path traversal attempts."""
    blocked = guardrail_before_tool("execute_idempotent_action", {"target": "../../etc/passwd"}, None)
    assert blocked is not None
    assert blocked["status"] == "blocked"

    allowed = guardrail_before_tool("execute_idempotent_action", {"target": "order_123"}, None)
    assert allowed is None
