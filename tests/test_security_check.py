"""Tests for Git-aware file discovery and security checks in scripts/security_check.py."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import security_check  # noqa: E402


def _init_git_repo(repo_dir: Path) -> None:
    subprocess.run(["git", "init"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
    )


def test_discover_files_ignores_gitignored_env_and_adk_artifacts(tmp_path: Path) -> None:
    """Verify untracked .env and app/.adk files ignored via .gitignore are skipped."""
    _init_git_repo(tmp_path)
    (tmp_path / ".gitignore").write_text(".env\napp/.adk/\n", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET_TOKEN=local_only\n", encoding="utf-8")
    adk_dir = tmp_path / "app" / ".adk"
    adk_dir.mkdir(parents=True)
    (adk_dir / "session.json").write_text('{"token": "local"}', encoding="utf-8")

    (tmp_path / ".env.example").write_text("SECRET_TOKEN=\n", encoding="utf-8")
    src_dir = tmp_path / "app"
    (src_dir / "main.py").write_text("print('ok')\n", encoding="utf-8")

    discovered = security_check.discover_files_to_scan(tmp_path)
    names = {p.relative_to(tmp_path.resolve()).as_posix() for p in discovered}

    assert ".env" not in names
    assert "app/.adk/session.json" not in names
    assert ".env.example" in names
    assert "app/main.py" in names

    violations = [v for p in discovered for v in security_check.scan_file(p)]
    assert violations == []


def test_discover_files_catches_force_staged_env_and_deleted_tracked_files(tmp_path: Path) -> None:
    """Verify git add -f .env is still caught and deleted tracked files do not fail discovery."""
    _init_git_repo(tmp_path)
    (tmp_path / ".gitignore").write_text(".env\n", encoding="utf-8")
    (tmp_path / ".env").write_text("API_KEY=secret\n", encoding="utf-8")
    obsolete = tmp_path / "obsolete.py"
    obsolete.write_text("print('bye')\n", encoding="utf-8")

    subprocess.run(["git", "add", "obsolete.py"], cwd=tmp_path, check=True, capture_output=True)
    obsolete.unlink()
    subprocess.run(["git", "add", "-f", ".env"], cwd=tmp_path, check=True, capture_output=True)

    discovered = security_check.discover_files_to_scan(tmp_path)
    names = {p.relative_to(tmp_path.resolve()).as_posix() for p in discovered}

    assert ".env" in names
    assert "obsolete.py" not in names

    violations = [v for p in discovered for v in security_check.scan_file(p)]
    assert any("Committed environment secrets file detected" in v for v in violations)


def test_discover_files_falls_back_cleanly_outside_git_repo(tmp_path: Path) -> None:
    """Verify non-Git directories still scan files via rglob and exclude .adk."""
    (tmp_path / "ok.py").write_text("print('hello')\n", encoding="utf-8")
    adk_dir = tmp_path / "app" / ".adk"
    adk_dir.mkdir(parents=True)
    (adk_dir / "state.json").write_text("{}", encoding="utf-8")

    discovered = security_check.discover_files_to_scan(tmp_path)
    names = {p.relative_to(tmp_path.resolve()).as_posix() for p in discovered}

    assert "ok.py" in names
    assert "app/.adk/state.json" not in names
