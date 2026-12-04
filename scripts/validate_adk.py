#!/usr/bin/env python3
"""Google ADK (Agent Development Kit) compliance validator.

Verifies:
1. Presence of standards/ADK.md specification when the 'adk' profile is active.
2. All ADK agent.py modules define `root_agent`.
3. No deprecated Gemini models (1.5, 2.0, 2.5, 3.5-flash, 3.7-flash) in ADK agents.
4. No direct legacy Google Workspace REST client imports (`googleapiclient` / `apiclient`)
   inside ADK agent packages (enforcing Workspace MCP / `gwscli` mandate).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DEPRECATED_MODEL_RE = re.compile(
    r"\b(?:gemini-1\.5-[a-z0-9.-]+|gemini-2\.0-[a-z0-9.-]+|gemini-2\.5-[a-z0-9.-]+|"
    r"gemini-3\.5-flash(?!-lite)|gemini-3\.7-flash[a-z0-9.-]*)\b",
    re.IGNORECASE,
)

LEGACY_WORKSPACE_RE = re.compile(
    r"^\s*(?:import|from)\s+(?:googleapiclient|apiclient)\b",
    re.MULTILINE,
)

IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
    "tests",
}


def validate_adk_directory(base_dir: Path, require_standard: bool = True) -> list[str]:
    """Validate ADK standard compliance under base_dir."""
    errors: list[str] = []

    if require_standard and not (base_dir / "standards" / "ADK.md").is_file():
        errors.append("Missing standards/ADK.md required by active 'adk' profile.")

    agent_files: list[Path] = []
    for candidate in base_dir.rglob("agent.py"):
        if any(part in IGNORE_DIRS for part in candidate.parts):
            continue
        agent_files.append(candidate)

    for agent_file in sorted(agent_files):
        content = agent_file.read_text(encoding="utf-8", errors="ignore")
        if not re.search(r"\broot_agent\b", content):
            errors.append(
                f"ADK agent {agent_file}: Missing required 'root_agent' symbol for adk CLI/web discovery."
            )

        package_dir = agent_file.parent
        for py_file in sorted(package_dir.rglob("*.py")):
            if any(part in IGNORE_DIRS for part in py_file.parts):
                continue
            py_text = py_file.read_text(encoding="utf-8", errors="ignore")

            bad_model = DEPRECATED_MODEL_RE.search(py_text)
            if bad_model:
                errors.append(
                    f"ADK agent {py_file}: Deprecated Gemini model '{bad_model.group(0)}' detected "
                    "(use gemini-4-hydrogen, gemini-4-neon, or gemini-4-carbon)."
                )

            if LEGACY_WORKSPACE_RE.search(py_text):
                errors.append(
                    f"ADK agent {py_file}: Legacy Google Workspace REST client ('googleapiclient') forbidden; "
                    "use Workspace MCP (McpToolset) or gwscli instead (standards/ADK.md)."
                )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Google ADK agent standards.")
    parser.add_argument(
        "--path",
        type=Path,
        default=ROOT,
        help="Root path to scan (default: repository root)",
    )
    parser.add_argument(
        "--skip-standard-check",
        action="store_true",
        help="Skip checking for standards/ADK.md",
    )
    args = parser.parse_args()

    errors = validate_adk_directory(
        args.path.resolve(),
        require_standard=not args.skip_standard_check,
    )
    if errors:
        print("\n❌ ADK COMPLIANCE CHECK FAILED:\n", file=sys.stderr)
        for err in errors:
            print(f"  • {err}", file=sys.stderr)
        print(f"\nTotal ADK errors: {len(errors)}", file=sys.stderr)
        return 1

    print("✅ Google ADK compliance check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
