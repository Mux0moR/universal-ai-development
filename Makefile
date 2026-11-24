.PHONY: help setup validate validate-i18n sync-i18n security test clean

PYTHON ?= python3

help:
	@echo "Universal AI Development Framework"
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@echo "  setup          Install pre-commit hooks and verify environment"
	@echo "  validate       Execute master project validation suite across active profiles"
	@echo "  validate-i18n  Validate i18n translation key parity across all 7 locales"
	@echo "  sync-i18n      Synchronize missing keys from en/common.json across locales"
	@echo "  security       Run automated security, secret leak, and Docker scanner"
	@echo "  test           Execute pytest unit test suites"
	@echo "  clean          Remove temporary caches, build artifacts, and pycache"

setup:
	@./scripts/install_hooks.sh

validate:
	@$(PYTHON) scripts/validate_project.py

validate-i18n:
	@$(PYTHON) scripts/validate_i18n.py

sync-i18n:
	@$(PYTHON) scripts/sync_i18n.py

security:
	@$(PYTHON) scripts/security_check.py

test:
	@pytest -v templates/telegram-rag-bot/tests

clean:
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@find . -type d -name ".pytest_cache" -exec rm -rf {} +
	@find . -type d -name ".ruff_cache" -exec rm -rf {} +
	@find . -type d -name ".mypy_cache" -exec rm -rf {} +
	@echo "✓ Cleanup completed."
