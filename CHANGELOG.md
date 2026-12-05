# Changelog

All notable changes to the **Universal AI Development Framework** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project strictly adheres to [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html)
as defined in [standards/VERSIONING.md](standards/VERSIONING.md).

## [Unreleased]

## [1.7.2] - 2026-12-05

### Changed
- **deps**: align ADK/GenAI/MCP/A2A template dependencies and TypeScript baselines

## [1.7.1] - 2026-12-05

### Fixed
- **security**: honor .gitignore during full repository scan via git ls-files

## [1.7.0] - 2026-12-04

### Added
- **meta**: add Apache-2.0 LICENSE, CITATION.cff, .zenodo.json, and ORCID attribution

## [1.6.2] - 2026-12-04

### Changed
- **readme**: add Zenodo DOI badge

## [1.6.1] - 2026-12-04

### Changed
- **deps**: align google-adk >= 2.16.0 and google-genai >= 3.7.0 baseline

## [1.6.0] - 2026-12-04

### Added
- **adk**: integrate Google ADK standard, MCP/A2A blueprint, and validation gates

## [1.5.0] - 2026-11-30

### Added
- **frontend**: integrate modern-web-guidance into TypeScript profile and Makefile

## [1.4.1] - 2026-11-25

### Fixed
- **ci**: install payment dependencies before running root tests in release workflow

## [1.4.0] - 2026-11-25

### Added
- **payments**: add provider-agnostic Payment Layer standard, idempotent ledger, and secret scan

## [1.3.0] - 2026-11-25

### Added
- **privacy**: add multi-jurisdiction Privacy-by-Design compliance (GDPR, UK GDPR, ePrivacy, CCPA, 152-FZ)

### Changed
- **manual**: add EN/RU developer manuals, interactive make guide, and drift tests

## [1.2.1] - 2026-11-25

### Fixed
- **ci**: install blueprint dependencies in tests.yml and fix tag glob in release.yml

## [1.2.0] - 2026-11-25

### Added
- Strict Semantic Versioning (`SemVer 2.0.0`) governance specification in `standards/VERSIONING.md`.
- `VERSION` file and `CHANGELOG.md` as authoritative version sources of truth.
- `version` metadata field in `config/project-profile.json` and `frameworkVersion` tracking in scaffolded projects (`scripts/create_new_project.sh`).
- `scripts/check_commit_msg.py` Conventional Commits validator wired as a `commit-msg` hook in `.pre-commit-config.yaml`.
- `scripts/bump_version.py` CLI tool for deterministic `patch` / `minor` / `major` and `--auto` SemVer increments with automated `CHANGELOG.md` generation.
- `Makefile` targets: `version`, `release-check`, `bump-patch`, `bump-minor`, `bump-major`.
- `.github/workflows/release.yml` automated tag verification and GitHub Release workflow.
- Root test suite in `tests/test_versioning.py` covering SemVer parsing, commit validation, version bumping, and project parity checks.

### Changed
- `scripts/validate_project.py` now enforces strict SemVer syntax and parity across `VERSION`, `config/project-profile.json`, and `CHANGELOG.md`.
- Updated `standards/GIT.md`, `standards/GLOBAL.md`, `GEMINI.md`, `CONTRIBUTING.md`, and `README.md` with SemVer lifecycle policies (and fixed outdated 6-locale reference in `CONTRIBUTING.md`).

## [1.1.0] - 2026-11-24

### Added
- Greek interface language (`el` / `EL` / `🇬🇷 Ελληνικά`) across framework policies, dictionaries, `telegram-rag-bot`, and scaffolder (scaling to 7 synchronized locales with `en` as mandatory default).
- `scripts/sync_i18n.py` utility for automated 7-locale key synchronization from `locales/en`.
- Cross-agent compatibility adapters: `CLAUDE.md`, `.cursorrules`, and `.github/copilot-instructions.md`.
- Root `Makefile` and `-v` / `--venv` option in `scripts/create_new_project.sh`.
- Interactive inline main menu (`/start`, `/help`, `/lang`, `/clear`, `/id`) and Telegram command registration (`setup_bot_commands`) in `telegram-rag-bot`.
- Server update script `deploy/update.sh`, `Makefile`, and `README_RU.md` in `telegram-rag-bot`.

### Security
- XML boundary delimitation (`<wiki_context>`, `<dialog_history>`, `<user_query>`) and anti-jailbreak safety settings in `telegram-rag-bot` `AIService`.
- Enhanced `scripts/security_check.py` to block accidental `.env` commits and enforce non-root `USER` in Dockerfiles.

### Fixed
- Sliding window dialog continuity in `telegram-rag-bot` (avoiding repeated greetings and preserving voice/video note context).
- Docker `pip install` timeout and retry resilience in `telegram-rag-bot`.

## [1.0.0] - 2026-11-20

### Added
- Initial Universal AI Development Framework (`GEMINI.md`, `.agents/rules/*`, `standards/*`, `config/project-profile.json`, `config/i18n-policy.json`).
- Automated quality gates (`validate_project.py`, `validate_i18n.py`, `security_check.py`, `validate_n8n.py`, pre-commit hooks, GitHub Actions).
- Project scaffolder `scripts/create_new_project.sh` and production `telegram-rag-bot` blueprint with B2B 4-contour handover package and VPS deployment runbook.
- Living Standard & Blueprint Evolution policy with visual mockups.
