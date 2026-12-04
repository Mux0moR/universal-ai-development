"""Reference Google ADK root_agent with Two-Phase Intent and guardrail callbacks."""

from __future__ import annotations

import logging
import os
from typing import Any

from google.adk.agents import Agent

logger = logging.getLogger(__name__)

# In-memory intent ledger for Pre-flight Reconciliation (swap for SQLite/Postgres in production)
_INTENT_LEDGER: dict[str, str] = {}


def check_service_health(service_name: str) -> dict[str, Any]:
    """Check operational status of a named internal service.

    Args:
        service_name: Logical identifier of the service to inspect.

    Returns:
        Structured health payload with status and service name.
    """
    cleaned = service_name.strip()
    if not cleaned:
        return {"status": "error", "error": "service_name must not be empty"}
    return {"status": "healthy", "service": cleaned}


def execute_idempotent_action(
    action_id: str,
    target: str,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Execute a side-effecting operation guarded by Two-Phase Intent.

    Args:
        action_id: Unique idempotency key for this operation.
        target: Target resource identifier.
        dry_run: When True, simulates execution without mutating external state.

    Returns:
        Execution result with Two-Phase Intent state.
    """
    existing_state = _INTENT_LEDGER.get(action_id)
    if existing_state == "COMMITTED":
        return {
            "status": "already_committed",
            "action_id": action_id,
            "target": target,
            "idempotent_replay": True,
        }

    if dry_run:
        return {
            "status": "dry_run_ok",
            "action_id": action_id,
            "target": target,
        }

    # Phase 1: Record IN_FLIGHT intent before performing external work
    _INTENT_LEDGER[action_id] = "IN_FLIGHT"
    # Phase 2: Mark COMMITTED after deterministic success
    _INTENT_LEDGER[action_id] = "COMMITTED"
    return {
        "status": "committed",
        "action_id": action_id,
        "target": target,
        "idempotent_replay": False,
    }


def guardrail_before_tool(
    tool: Any,
    args: dict[str, Any],
    tool_context: Any,
) -> dict[str, Any] | None:
    """Validate tool arguments against path traversal and unsafe inputs before execution."""
    for key, value in args.items():
        if isinstance(value, str) and (".." in value or value.startswith("/etc/")):
            tool_name = getattr(tool, "name", str(tool))
            logger.warning("Blocked unsafe argument '%s' in ADK tool '%s'", key, tool_name)
            return {
                "status": "blocked",
                "reason": f"Security guardrail rejected unsafe path argument '{key}'.",
            }
    return None


root_agent = Agent(
    name="enterprise_assistant",
    model=os.getenv("ADK_MODEL", "gemini-4-hydrogen"),
    description="Standards-compliant Google ADK agent supporting typed tools, MCP, and Two-Phase Intent.",
    instruction=(
        "You are a disciplined enterprise AI assistant built under the Universal AI Development Standard.\n"
        "1. Always verify state via read-only tools or dry_run=True before mutating external systems.\n"
        "2. Use unique idempotency keys (action_id) on every state-changing call.\n"
        "3. Never fabricate tool outputs or expose secrets."
    ),
    tools=[check_service_health, execute_idempotent_action],
    before_tool_callback=guardrail_before_tool,
)
