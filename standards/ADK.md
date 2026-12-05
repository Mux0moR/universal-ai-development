# Standard: Google Agent Development Kit (ADK), MCP & A2A

## 1. SDK & Model Baseline
- **Python SDK**: `google-adk >= 2.16.0` paired with `google-genai >= 3.7.0`.
- **TypeScript SDK**: `@google/adk >= 2.5.0` paired with `@google/genai >= 3.7.0`.
- **Mandatory Task-to-Model Alignment** (never use deprecated `gemini-1.5-*`, `gemini-2.0-*`, `gemini-2.5-*`, `gemini-3.5-flash`, or `gemini-3.7-flash` in new agents):
  - `gemini-4-hydrogen`: Primary everyday workhorse for tool-heavy and multi-agent workflows.
  - `gemini-4-neon`: Fast frontier execution and end-to-end analytics.
  - `gemini-4-carbon`: Deep deductive reasoning, security defense, and complex architecture.
  - `gemini-decision-1` / `gemini-3.5-flash-lite`: Ultra-fast triage and rubric routing.
  - `gemma-4-31b-it` / `gemma-4-26b-a4b-it`: Air-gapped / strict 152-FZ on-premise inference.

---

## 2. Code-First Agent Architecture
1. **Standard Package Layout**:
   - Expose `root_agent` inside `app/agent.py` (with `app/__init__.py` importing `agent`) so `adk web`, `adk run`, and `adk api_server` discover the agent out of the box.
   - Separate deterministic tools (`tools/`), sub-agents (`sub_agents/`), and evaluation suites (`tests/`).
2. **Orchestration Primitives**:
   - Use `LlmAgent` (aliased as `Agent`) for tool-calling reasoning nodes, and deterministic workflows (`SequentialAgent`, `ParallelAgent`, `LoopAgent`) where step ordering is fixed.
3. **Two-Phase Intent & Typed Tools**:
   - Every tool must use strict Python type hints and clear docstrings (consumed by Gemini as the JSON tool schema).
   - Side-effecting tools (payments, DB writes, external webhooks) MUST enforce **Two-Phase Intent** (`IN_FLIGHT` -> `COMMITTED`) and an idempotency key (`standards/GLOBAL.md`, `standards/PAYMENTS.md`).

---

## 3. Protocols: MCP, Google Workspace & A2A
1. **Model Context Protocol (MCP)**:
   - Connect external context and tools via ADK `McpToolset` rather than custom ad-hoc HTTP wrappers.
2. **Google Workspace Mandate (Deadline: Feb 1, 2027)**:
   - AI agents accessing Google Workspace (Gmail, Drive, Docs, Sheets, Calendar) MUST use official **Google Workspace MCP Servers** or **`gwscli`** (`@googleworkspace/cli >= 0.22.5`).
   - Direct legacy REST client libraries (`googleapiclient` / `google-api-python-client`) inside ADK agent packages are forbidden.
3. **Agent-to-Agent (A2A) Protocol**:
   - Expose remote sub-agents and cross-framework services via standard A2A agent cards and endpoints rather than proprietary RPC payloads.

---

## 4. Security, Privacy & Guardrails
- **Credential Isolation**: Load `GEMINI_API_KEY` / `GOOGLE_API_KEY` strictly from environment variables via `pydantic-settings` or secret vaults (`SecretStr`).
- **Callback Guardrails**: Attach `before_tool_callback` / `before_model_callback` to validate arguments, prevent path traversal, block unauthorized tool invocations, and mask PII in logs (`standards/PRIVACY.md`).
- **Evaluation & Verification**:
  ```bash
  make adk-check   # Validates ADK structure, modern models, and MCP compliance
  adk web          # Local visual inspection & trace debugging
  pytest -v        # Unit tests for tools, callbacks, and agent wiring
  ```
