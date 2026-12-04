# Google ADK AI Agent Blueprint (MCP & A2A Ready)

Production-grade starter agent engineered under [standards/ADK.md](../../standards/ADK.md), [standards/GLOBAL.md](../../standards/GLOBAL.md), and [standards/PRIVACY.md](../../standards/PRIVACY.md).

## Architecture Overview
- **Framework**: `google-adk >= 2.16.0` (Agent Development Kit) + `google-genai >= 3.7.0`.
- **Default Workhorse Model**: `gemini-4-hydrogen` (configurable via `ADK_MODEL`; escalate deep deductive tasks to `gemini-4-carbon`).
- **Protocols**:
  - **MCP**: Connect external tools and Google Workspace via `McpToolset` or `gwscli` (legacy `googleapiclient` REST wrappers are forbidden).
  - **A2A**: Ready for Agent-to-Agent orchestration via `adk api_server`.
- **Safety & Idempotency**:
  - `guardrail_before_tool` callback enforces path-traversal checks and PII-safe argument inspection.
  - `execute_idempotent_action` implements Two-Phase Intent (`IN_FLIGHT` -> `COMMITTED`) and Pre-flight Reconciliation.

## Quick Start
```bash
cp .env.example .env
# Set GEMINI_API_KEY in .env

# Run interactive developer UI
adk web .

# Run CLI chat session
adk run app

# Execute tests & ADK compliance gate
pytest -v
make adk-check
```
