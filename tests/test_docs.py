"""Automated tests ensuring developer manuals and interactive CLI guide stay in sync."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import dev_guide  # noqa: E402


def _extract_make_targets(makefile_path: Path) -> set[str]:
    text = makefile_path.read_text(encoding="utf-8")
    return set(re.findall(r"^([a-zA-Z0-9_-]+):", text, flags=re.MULTILINE))


def test_developer_manuals_exist_and_reference_valid_scripts() -> None:
    """Verify both EN and RU manuals exist and every referenced script exists."""
    en_manual = ROOT / "docs" / "DEVELOPER_MANUAL.md"
    ru_manual = ROOT / "docs" / "DEVELOPER_MANUAL_RU.md"

    assert en_manual.is_file()
    assert ru_manual.is_file()

    en_text = en_manual.read_text(encoding="utf-8")
    ru_text = ru_manual.read_text(encoding="utf-8")

    for i in range(1, 8):
        assert f"## {i}. Scenario:" in en_text
        assert f"## {i}. Сценарий {i}:" in ru_text

    # Every scripts/<name>.(py|sh) mentioned in either manual must exist
    for text in (en_text, ru_text):
        referenced_scripts = set(re.findall(r"scripts/([a-zA-Z0-9_]+\.(?:py|sh))", text))
        assert referenced_scripts, "Expected manuals to reference framework scripts"
        for script_name in referenced_scripts:
            assert (SCRIPTS_DIR / script_name).is_file(), (
                f"Manual references missing script: scripts/{script_name}"
            )


def test_documented_make_targets_exist() -> None:
    """Verify every `make <target>` command in manuals exists in root or bot Makefile."""
    root_targets = _extract_make_targets(ROOT / "Makefile")
    bot_targets = _extract_make_targets(ROOT / "templates" / "telegram-rag-bot" / "Makefile")
    all_valid_targets = root_targets | bot_targets

    en_text = (ROOT / "docs" / "DEVELOPER_MANUAL.md").read_text(encoding="utf-8")
    ru_text = (ROOT / "docs" / "DEVELOPER_MANUAL_RU.md").read_text(encoding="utf-8")

    for text in (en_text, ru_text):
        referenced_targets = set(re.findall(r"\bmake\s+([a-zA-Z0-9_-]+)", text))
        assert referenced_targets
        for target in referenced_targets:
            assert target in all_valid_targets, (
                f"Manual references unknown make target: 'make {target}'"
            )


def test_dev_guide_runs_for_all_topics() -> None:
    """Verify interactive CLI guide renders cleanly for every supported topic."""
    for topic in dev_guide.TOPICS:
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "dev_guide.py"), "--topic", topic, "--no-color"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"dev_guide.py failed for topic '{topic}': {result.stderr}"
        assert len(result.stdout.strip()) > 0
