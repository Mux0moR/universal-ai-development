# Standard: Global Engineering Philosophy & Quality Gates

## 1. Core Principles
- **One Technical Language**: English is the sole language for identifiers, code comments, docstrings, technical documentation, commits, issues, and PRs.
- **Multilingual User Experience**: Six supported interface languages (`en`, `de`, `fr`, `fi`, `ru`, `ka`). Default is English (`en`). Georgian uses directory `ka` and UI label `GE`.
- **Security by Default**: Zero secret leaks, mandatory TLS, Row-Level Security, defense-in-depth, and PII sanitization.
- **Automated Verification**: If a standard can be checked by code, it MUST be enforced via automated linters, scripts, and pre-commit hooks.
- **Resilience & Idempotency**: Workflows and state mutations adhere to Two-Phase Intent (`IN_FLIGHT` -> `COMMITTED`) and Pre-Flight Reconciliation.

## 2. Agent Autonomy Boundaries
The AI agent operates autonomously within approved task boundaries:
- **Autonomous Scope**: Writing modular code, refactoring within existing patterns, adding tests, updating translations across all 6 locales, formatting, resolving lint errors.
- **Human Approval Required**:
  - Dropping tables, altering production schemas without migration files.
  - Adding new unvetted third-party production dependencies.
  - Modifying security policies or disabling verification checks.
  - Bypassing Git pre-commit hooks (`--no-verify` is strictly prohibited).

## 3. Definition of Done (DoD)
A task is considered complete only when:
1. All changes conform to active profile standards in `standards/`.
2. New user-facing strings are fully synchronized across all 6 locales in `locales/`.
3. Automated validations (`validate_project.py`, `validate_i18n.py`, `security_check.py`) pass without warnings or errors.
4. Relevant unit and integration tests are executed and pass.
5. All staged changes pass Git pre-commit hooks cleanly.
6. A concise report in the conversational language is presented to the user.
