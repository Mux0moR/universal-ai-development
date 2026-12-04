"""Unit tests for Google ADK compliance validator (scripts/validate_adk.py)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_adk  # noqa: E402


def test_root_repo_adk_compliance_passes() -> None:
    """Verify the framework repo and templates/ai-agent pass ADK validation."""
    assert validate_adk.validate_adk_directory(ROOT, require_standard=True) == []


def test_adk_validator_rejects_missing_standard_and_root_agent(tmp_path: Path) -> None:
    """Verify missing standards/ADK.md and missing root_agent are flagged."""
    app_dir = tmp_path / "app"
    app_dir.mkdir(parents=True)
    (app_dir / "agent.py").write_text("model = 'gemini-4-hydrogen'\n", encoding="utf-8")

    errors = validate_adk.validate_adk_directory(tmp_path, require_standard=True)
    assert any("standards/ADK.md" in e for e in errors)
    assert any("root_agent" in e for e in errors)


def test_adk_validator_rejects_deprecated_models_and_legacy_workspace_rest(tmp_path: Path) -> None:
    """Verify deprecated Gemini models and googleapiclient Workspace REST are rejected."""
    (tmp_path / "standards").mkdir()
    (tmp_path / "standards" / "ADK.md").write_text("# ADK\n", encoding="utf-8")

    app_dir = tmp_path / "app"
    app_dir.mkdir()
    (app_dir / "agent.py").write_text(
        "from googleapiclient.discovery import build\n"
        "root_agent = {'model': 'gemini-2.0-flash'}\n",
        encoding="utf-8",
    )

    errors = validate_adk.validate_adk_directory(tmp_path, require_standard=True)
    assert any("Deprecated Gemini model" in e for e in errors)
    assert any("googleapiclient" in e for e in errors)

    # Clean modern ADK file should pass
    (app_dir / "agent.py").write_text(
        "root_agent = {'model': 'gemini-4-hydrogen'}\n",
        encoding="utf-8",
    )
    assert validate_adk.validate_adk_directory(tmp_path, require_standard=True) == []
