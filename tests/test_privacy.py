"""Unit tests for multi-jurisdiction privacy compliance validation."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_privacy  # noqa: E402


def _load_root_policy() -> dict:
    return json.loads((ROOT / "config" / "privacy-policy.json").read_text(encoding="utf-8"))


def test_root_privacy_policy_is_compliant() -> None:
    """Verify the framework default privacy-policy.json passes all jurisdiction checks."""
    policy = _load_root_policy()
    assert validate_privacy.validate_privacy_policy(policy) == []


def test_gdpr_and_eprivacy_rejects_opt_out_and_infinite_retention() -> None:
    """Verify EU/UK GDPR & ePrivacy require opt-in cookies, DSAR, and bounded retention."""
    policy = _load_root_policy()
    bad_policy = copy.deepcopy(policy)
    bad_policy["consent"]["cookieMode"] = "opt-out"
    bad_policy["retention"]["auditLogRetentionDays"] = 0
    bad_policy["dataSubjectRights"]["maxResponseDays"] = 45

    errors = validate_privacy.validate_privacy_policy(bad_policy)
    assert any("opt-in" in e for e in errors)
    assert any("auditLogRetentionDays" in e for e in errors)
    assert any("maxResponseDays" in e for e in errors)


def test_ccpa_requires_gpc_signal_and_do_not_sell() -> None:
    """Verify US_CCPA_CPRA requires Sec-GPC signal honoring and opt-out support."""
    policy = _load_root_policy()
    bad_policy = copy.deepcopy(policy)
    bad_policy["consent"]["honorGpcSignal"] = False
    bad_policy["consent"]["doNotSellOrShareSupport"] = False

    errors = validate_privacy.validate_privacy_policy(bad_policy)
    assert any("honorGpcSignal" in e for e in errors)
    assert any("doNotSellOrShareSupport" in e for e in errors)


def test_152fz_requires_explicit_residency_and_consent_proof() -> None:
    """Verify RU_152FZ enforces explicit database residency and consent logging."""
    policy = _load_root_policy()
    bad_policy = copy.deepcopy(policy)
    bad_policy["residencyAndTransfers"]["primaryStorageResidency"] = "unspecified"
    bad_policy["consent"]["recordConsentProof"] = False

    errors = validate_privacy.validate_privacy_policy(bad_policy)
    assert any("primaryStorageResidency" in e for e in errors)
    assert any("recordConsentProof" in e for e in errors)


def test_privacy_antipattern_scanner_catches_insecure_cookie_and_raw_pii(tmp_path: Path) -> None:
    """Verify scanner detects insecure set_cookie and raw sensitive PII logging."""
    bad_app = tmp_path / "app.py"
    bad_app.write_text(
        'logger.info(f"User passport_number={user_passport}")\n'
        'response.set_cookie("sid", "abc123")\n',
        encoding="utf-8",
    )

    errors = validate_privacy.scan_privacy_antipatterns(tmp_path)
    assert any("Sensitive PII" in e for e in errors)
    assert any("set_cookie()" in e for e in errors)

    good_app = tmp_path / "good_app.py"
    bad_app.unlink()
    good_app.write_text(
        'response.set_cookie("sid", "abc", httponly=True, secure=True, samesite="lax")\n',
        encoding="utf-8",
    )
    assert validate_privacy.scan_privacy_antipatterns(tmp_path) == []
