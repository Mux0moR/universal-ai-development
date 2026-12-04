"""Unit tests for strict Semantic Versioning (SemVer 2.0.0) tooling and gates."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import bump_version  # noqa: E402
import check_commit_msg  # noqa: E402
import validate_project  # noqa: E402


def test_parse_and_bump_semver() -> None:
    """Verify strict SemVer parsing and patch/minor/major increments."""
    assert bump_version.parse_semver("1.2.3") == (1, 2, 3)
    assert bump_version.bump_semver("1.1.0", "patch") == "1.1.1"
    assert bump_version.bump_semver("1.1.1", "minor") == "1.2.0"
    assert bump_version.bump_semver("1.2.5", "major") == "2.0.0"

    for bad in ("v1.2.0", "1.2", "01.2.0", "1.2.3.4", "latest"):
        with pytest.raises(ValueError):
            bump_version.parse_semver(bad)


def test_classify_commits_semver_levels() -> None:
    """Verify Conventional Commits map deterministically to PATCH / MINOR / MAJOR."""
    assert (
        bump_version.classify_commits(
            [
                ("fix(scripts): handle empty locale file", ""),
                ("docs(readme): fix typo", ""),
                ("i18n(el): refine translation", ""),
                ("security(docker): enforce non-root user", ""),
            ]
        )
        == "patch"
    )

    assert (
        bump_version.classify_commits(
            [
                ("fix(scripts): minor bugfix", ""),
                ("feat(templates): add new agent blueprint", ""),
            ]
        )
        == "minor"
    )

    assert (
        bump_version.classify_commits(
            [
                ("feat(templates): add new blueprint", ""),
                ("feat(config)!: rename project-profile schema keys", ""),
            ]
        )
        == "major"
    )

    assert (
        bump_version.classify_commits(
            [
                ("refactor(generator): redesign CLI options", "BREAKING CHANGE: removed --legacy"),
            ]
        )
        == "major"
    )


def test_check_commit_msg_validation() -> None:
    """Verify Conventional Commits enforcement and non-ASCII rejection."""
    valid_msgs = [
        "feat(standards): add SemVer tooling",
        "fix(i18n): repair Greek key sync",
        "feat(config)!: breaking profile schema update",
        "Merge pull request #12 from org/feat-x",
        "Revert \"feat(i18n): revert test\"",
    ]
    for msg in valid_msgs:
        ok, err = check_commit_msg.validate_commit_message(msg)
        assert ok is True, f"Expected valid for '{msg}', got: {err}"

    invalid_msgs = [
        "",
        "updated some files",
        "feat: Добавить русский текст",
        "unknown(scope): invalid commit type",
        "feat(BadScope): uppercase scope",
    ]
    for msg in invalid_msgs:
        ok, _ = check_commit_msg.validate_commit_message(msg)
        assert ok is False, f"Expected rejection for '{msg}'"


def test_format_and_update_changelog(tmp_path: Path) -> None:
    """Verify Keep-a-Changelog generation and insertion under [Unreleased]."""
    section = bump_version.format_changelog_section(
        "1.2.1",
        [
            ("feat(templates): add mcp server preset", ""),
            ("fix(scripts): fix path resolution", ""),
        ],
        release_date="2026-11-25",
    )
    assert "## [1.2.1] - 2026-11-25" in section
    assert "### Added" in section
    assert "**templates**: add mcp server preset" in section
    assert "### Fixed" in section

    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("# Changelog\n\n## [Unreleased]\n\n## [1.2.0] - 2026-11-25\n", encoding="utf-8")
    bump_version.update_changelog_file(changelog, section)
    updated = changelog.read_text(encoding="utf-8")
    assert updated.index("## [1.2.1]") < updated.index("## [1.2.0]")


def test_validate_project_semver_parity(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify validate_project detects version drift and validates clean SemVer parity."""
    version_file = tmp_path / "VERSION"
    changelog_file = tmp_path / "CHANGELOG.md"

    monkeypatch.setattr(validate_project, "VERSION_FILE", version_file)
    monkeypatch.setattr(validate_project, "CHANGELOG_FILE", changelog_file)
    citation_file = tmp_path / "CITATION.cff"
    monkeypatch.setattr(validate_project, "CITATION_FILE", citation_file)

    # Missing VERSION file
    assert validate_project.check_semver_parity({"version": "1.2.0"})

    # Mismatched profile version
    version_file.write_text("1.2.0\n", encoding="utf-8")
    changelog_file.write_text("## [1.2.0] - 2026-11-25\n", encoding="utf-8")
    drift_errors = validate_project.check_semver_parity({"version": "1.1.0"})
    assert any("Version drift" in err for err in drift_errors)

    # Missing CHANGELOG entry
    changelog_file.write_text("## [1.0.0] - 2026-11-20\n", encoding="utf-8")
    cl_errors = validate_project.check_semver_parity({"version": "1.2.0"})
    assert any("CHANGELOG.md" in err for err in cl_errors)

    # Clean match
    changelog_file.write_text("## [1.2.0] - 2026-11-25\n", encoding="utf-8")
    assert validate_project.check_semver_parity({"version": "1.2.0"}) == []

    # CITATION.cff drift detection and sync via update_citation_file
    citation_file.write_text(
        'cff-version: 1.2.0\nversion: "1.1.0"\ndate-released: "2026-11-01"\n',
        encoding="utf-8",
    )
    cit_errors = validate_project.check_semver_parity({"version": "1.2.0"})
    assert any("CITATION.cff" in err for err in cit_errors)

    bump_version.update_citation_file(citation_file, "1.2.0", release_date="2026-12-04")
    assert validate_project.check_semver_parity({"version": "1.2.0"}) == []
    updated_citation = citation_file.read_text(encoding="utf-8")
    assert 'version: "1.2.0"' in updated_citation
    assert 'date-released: "2026-12-04"' in updated_citation
