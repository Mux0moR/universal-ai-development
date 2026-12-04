# Universal AI Development Framework

[![DOI](https://zenodo.org/badge/github/1469910253.svg)](https://doi.org/10.5281/zenodo.24832252)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0008--0186--4421-A6CE39?logo=orcid&logoColor=white)](https://orcid.org/0009-0008-0186-4421)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

> **One Codebase · One Technical Language · Seven Interface Languages (Default: EN) · Automated Quality Control**
> Unified engineering standard and quality gates for **Gemini CLI** and **Google Antigravity**.
>
> 📖 **Daily Reference**: [Developer Manual (EN)](docs/DEVELOPER_MANUAL.md) · [Мануал разработчика (RU)](docs/DEVELOPER_MANUAL_RU.md) · Terminal Cheatsheet: `make guide`

---

## 1. Overview & Core Philosophy

The fundamental principle of this framework:
> **An autonomous AI agent can independently write, modify, and refactor code, but cannot silently bypass or weaken quality, security, and localization standards.**

The framework operates through **Three Concentric Levels of Control**:

```
+-------------------------------------------------------------------------+
| Level 1: AI Agent Rules                                                 |
| GEMINI.md · .agents/rules/* · standards/* · config/project-profile.json  |
+-------------------------------------------------------------------------+
                                    │
                                    ▼
+-------------------------------------------------------------------------+
| Level 2: Automated Code Validation                                      |
| scripts/validate_i18n.py · scripts/security_check.py                    |
| scripts/validate_n8n.py  · scripts/validate_project.py                  |
+-------------------------------------------------------------------------+
                                    │
                                    ▼
+-------------------------------------------------------------------------+
| Level 3: Git & CI Protection                                            |
| Local Git Pre-Commit Hooks · Remote GitHub Actions (Quality/Security/CI)|
+-------------------------------------------------------------------------+
```

---

## 2. Supported Technology Profiles

Governed dynamically by `config/project-profile.json`:

### Profile A: Full Stack Development
- **Backend**: Python 3.12+, FastAPI, Pydantic v2, Ruff, Mypy strict, Pytest.
- **Frontend**: TypeScript, React, Vite, ESLint, Prettier.
- **Localization**: Centralized i18n dictionary system with 6 supported languages.

### Profile B: Automation & AI Infrastructure
- **Containers**: Docker, Docker Compose, unprivileged users, minimal base images, Hadolint.
- **Automation**: n8n workflows with credential isolation and English node naming.
- **Database**: Supabase, PostgreSQL, numbered migrations, mandatory Row Level Security (RLS).
- **AI Integrations**: Google ADK (`google-adk >= 2.16.0`), Google GenAI SDK (`google-genai >= 3.7.0`, `gemini-4-hydrogen`, `gemini-4-carbon`), MCP (`McpToolset`), A2A.

---

## 3. Multilingual Policy (7 Locales)

All user-facing text is localized across 7 mandatory locales. English is the mandatory default and fallback:

| Language | Directory / BCP 47 Code | UI Display Code | Default |
| :--- | :--- | :--- | :--- |
| **English** | `en` | `EN` | **YES** |
| **German** | `de` | `DE` | NO |
| **French** | `fr` | `FR` | NO |
| **Finnish** | `fi` | `FI` | NO |
| **Russian** | `ru` | `RU` | NO |
| **Georgian** | `ka` | `GE` | NO |
| **Greek** | `el` | `EL` | NO |

> **Note on Georgian & Greek**: In technical directory paths and JSON configurations, standard BCP 47 codes (`ka` and `el`) are used. For user interfaces, the display tags `GE` and `EL` are utilized.

---

## 4. Repository Structure

```
universal-ai-development/
│
├── GEMINI.md                    # Master AI standard (Gemini CLI & Antigravity)
├── CLAUDE.md                    # Claude Code & Anthropic guidelines adapter
├── .cursorrules                 # Cursor AI & Windsurf editor rules
├── README.md                    # Framework documentation
├── CHANGELOG.md                 # SemVer release history
├── VERSION                      # Current framework SemVer (X.Y.Z)
├── CONTRIBUTING.md              # Contribution guidelines
├── Makefile                     # Developer CLI workflow orchestrator
├── .pre-commit-config.yaml      # Git pre-commit & commit-msg configuration
│
├── .agents/
│   └── rules/
│       ├── development.md       # Antigravity development lifecycle rule
│       ├── security.md          # Zero-Trust & DevSecOps rule
│       └── localization.md      # Multilingual parity rule
│
├── .gemini/
│   └── settings.json            # Gemini CLI settings
│
├── standards/
│   ├── GLOBAL.md                # Core philosophy & Definition of Done
│   ├── PYTHON.md                # Python, FastAPI, Ruff, Mypy standards
│   ├── TYPESCRIPT.md            # TypeScript, React, ESLint standards
│   ├── DOCKER.md                # Docker, Compose & Container hardening
│   ├── N8N.md                   # n8n workflow standards & idempotency
│   ├── SUPABASE.md              # PostgreSQL migrations & RLS policies
│   ├── GIT.md                   # Conventional Commits & branching
│   ├── VERSIONING.md            # Strict SemVer 2.0.0 policy & release gates
│   ├── PRIVACY.md               # Multi-jurisdiction GDPR/CCPA/152-FZ controls
│   ├── PAYMENTS.md              # Provider-agnostic payment & ledger standards
│   └── ADK.md                   # Google ADK, MCP, Workspace CLI & A2A standards
│
├── config/
│   ├── i18n-policy.json         # Localization policy configuration
│   ├── privacy-policy.json      # Multi-jurisdiction privacy baseline
│   └── project-profile.json     # Active technology profile selector
│
├── locales/                     # Centralized localization dictionaries
│   ├── en/                      # English (Default)
│   ├── de/                      # German
│   ├── fr/                      # French
│   ├── fi/                      # Finnish
│   ├── ru/                      # Russian
│   ├── ka/                      # Georgian (UI tag: GE)
│   └── el/                      # Greek (UI tag: EL)
│
├── scripts/
│   ├── install_hooks.sh         # One-step Git & pre-commit setup script
│   ├── validate_i18n.py         # 7-locale key consistency validator (English default)
│   ├── sync_i18n.py             # Automated i18n synchronization across 7 locales
│   ├── security_check.py        # Secret leak, TLS & Docker non-root scanner
│   ├── validate_privacy.py      # Multi-jurisdiction privacy & cookie validator
│   ├── validate_adk.py          # Google ADK model, root_agent & MCP validator
│   ├── validate_n8n.py          # n8n workflow JSON validator
│   ├── validate_project.py      # Master project profile & SemVer orchestrator
│   ├── check_commit_msg.py      # Conventional Commits hook validator
│   ├── bump_version.py          # Automated SemVer & CHANGELOG.md bumper
│   └── dev_guide.py             # Interactive terminal developer guide (`make guide`)
│
├── docs/
│   ├── DEVELOPER_MANUAL.md      # Canonical English developer playbook
│   └── DEVELOPER_MANUAL_RU.md   # Russian practical developer handbook
│
├── .github/
│   ├── copilot-instructions.md  # GitHub Copilot agent directives
│   └── workflows/
│       ├── quality.yml          # Pre-commit & i18n CI gate
│       ├── security.yml         # Security & secret scan CI gate
│       └── tests.yml            # Automated test runner CI
│
└── templates/
    ├── fullstack/               # FastAPI + React scaffolding
    ├── automation/              # n8n + Docker + Supabase scaffolding
    ├── ai-agent/                # Google ADK (google-adk, MCP, A2A) blueprint
    ├── payments/                # Idempotent multi-provider payment ledger & HMAC verifier
    └── privacy/                 # RoPA & Subprocessor legal handover template
```

---

## 5. Project Scaffolder & Production Blueprints

The framework includes a standalone CLI generator ([`scripts/create_new_project.sh`](scripts/create_new_project.sh)) to scaffold new standardized repositories in seconds:

### Blank Project (Standard Quality Gates Only)
```bash
./scripts/create_new_project.sh \
  --name my_new_app \
  --target /path/to/my_new_app \
  --profiles python,docker
```

### Production Blueprint: `telegram-rag-bot` (Golden Reference)
Scaffolds a complete, battle-tested multimodal AI assistant with Wiki-First RAG, native voice & video speech perception, interactive `/admin` control panel, and SQLite audit logging:
```bash
./scripts/create_new_project.sh \
  --name auto_dealership_bot \
  --target /home/ingvar/clients/auto_dealership_bot \
  --template telegram-rag-bot
```

The generated project comes with:
- Full `aiogram 3.x` async core and Google GenAI SDK integration (`gemini-3.5-flash-lite`);
- Section-based Markdown chunker and vector retrieval store;
- Interactive Telegram `/admin` dashboard and `/docs` article management;
- Persistent SQLite audit logging (`knowledge_audit_log`);
- Synchronized translations across all 7 locales (English as default);
- Complete test suite (`pytest`) passing out of the box;
- Hardened multi-stage `Dockerfile` and `docker-compose.yml` (Polling & Cloudflare Tunnel profiles).

---

## 6. Quick Start & Activation

### 1. Run Setup Script
```bash
./scripts/install_hooks.sh
```
This script:
1. Initializes a Git repository on `main` (if not already initialized).
2. Verifies `pre-commit` installation.
3. Installs Git pre-commit hooks.
4. Executes the validation suite across active profiles.

### 2. Developer Workflow via Makefile
Common engineering commands are centralized via `Makefile`:
```bash
make guide          # Show interactive developer cheatsheet (supports TOPIC=release|i18n|new|bot)
make validate       # Run master project quality gate across active profiles
make validate-i18n  # Validate translation consistency across all 7 locales
make sync-i18n      # Automatically synchronize missing keys from en/common.json
make security       # Scan for secret leaks, TLS bypasses, and Docker non-root
make test           # Execute pytest unit test suite
make version        # Show current VERSION and latest Git tag
make release-check  # Preview next SemVer bump and changelog notes
make setup          # Reinstall Git hooks and run profile validation
```

You can also execute individual scripts directly:
```bash
# Validate translation consistency across all 7 locales (English default)
python3 scripts/validate_i18n.py

# Synchronize missing translation keys across all 7 locales
python3 scripts/sync_i18n.py

# Scan for secret leaks and security anti-patterns
python3 scripts/security_check.py

# Validate exported n8n workflows
python3 scripts/validate_n8n.py

# Master validation orchestrator (reads project-profile.json)
python3 scripts/validate_project.py

# Run all pre-commit hooks manually
pre-commit run --all-files
```

---

## 7. Universal AI Agents Integration

This repository is designed to be agent-agnostic:

### Gemini CLI & Google Antigravity
- `GEMINI.md` is loaded automatically from the repository root.
- Antigravity detects specialized workspace rules in `.agents/rules/` and `standards/`.

### Claude Code (Anthropic)
- `CLAUDE.md` provides direct instructions, project guidelines, and key developer commands.

### Cursor AI & Windsurf
- `.cursorrules` provides immediate editor context, boundary rules, and DoD requirements.

### GitHub Copilot
- `.github/copilot-instructions.md` guides Copilot chat and code completions.

---

## 8. Living Standard & Semantic Versioning (SemVer)

The framework operates on a **Living Standard** methodology governed by strict [Semantic Versioning 2.0.0](standards/VERSIONING.md):
- **PATCH (`x.y.Z`)**: Bug fixes in validation scripts, security patches without breaking changes, documentation or translation typo fixes.
- **MINOR (`x.Y.0`)**: New template blueprints in `templates/`, new profiles in `standards/`, or new interface locales without breaking backward compatibility.
- **MAJOR (`X.0.0`)**: Breaking architectural rewrites, incompatible `config/project-profile.json` schema changes, or breaking CLI changes in `scripts/create_new_project.sh`.
- **Automated Enforcement**: Conventional Commits (`commit-msg` hook) drive `scripts/bump_version.py`, keeping `VERSION`, `config/project-profile.json`, `CHANGELOG.md`, and Git tags (`vX.Y.Z`) synchronized.

---

## 9. License & Citation
Licensed under the [Apache License 2.0](LICENSE). Citation metadata is maintained in [CITATION.cff](CITATION.cff) and [.zenodo.json](.zenodo.json) (ORCID: [0009-0008-0186-4421](https://orcid.org/0009-0008-0186-4421)).
