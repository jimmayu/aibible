#!/usr/bin/env python3
"""Load owner-controlled governance defaults."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "docs" / "governance_config.json"
LOCKED_PATH = ROOT / "docs" / "LOCKED_TERMS.json"


class GovernanceConfigError(ValueError):
    """Trusted governance config is missing or invalid."""


def load_governance(path: Path | None = None) -> dict:
    config_path = path or DEFAULT_PATH
    data = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise GovernanceConfigError("governance config must be an object")
    if data.get("schema_version") != "1.0.0":
        raise GovernanceConfigError("governance config schema_version must be 1.0.0")
    if data.get("automatic_approval") is not False:
        raise GovernanceConfigError("automatic_approval must stay false")
    if "pilot_mode" in data and not isinstance(data.get("pilot_mode"), bool):
        raise GovernanceConfigError("pilot_mode must be a boolean")
    if data.get("pilot_mode") is True and data.get("public_accounts_open") is True:
        raise GovernanceConfigError(
            "pilot_mode is refused while public_accounts_open is true"
        )
    if data.get("pilot_mode") is True and data.get("drafting_trusted_only") is not True:
        raise GovernanceConfigError(
            "pilot_mode requires drafting_trusted_only"
        )
    books = data.get("drafting_books")
    if not isinstance(books, list) or not books:
        raise GovernanceConfigError("drafting_books must be a non-empty array")
    policy = data.get("model_policy")
    if not isinstance(policy, dict):
        raise GovernanceConfigError("model_policy must be an object")
    if not isinstance(policy.get("weights"), dict) or not isinstance(policy.get("excluded"), list):
        raise GovernanceConfigError("model_policy weights and excluded are required")
    return data


def load_locked_terms(path: Path | None = None) -> dict:
    locked_path = path or LOCKED_PATH
    data = json.loads(locked_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("terms"), list):
        raise GovernanceConfigError("locked terms file must contain a terms array")
    return data


def model_excluded(model: str, governance: dict) -> bool:
    excluded = {
        str(item).strip().lower()
        for item in (governance.get("model_policy") or {}).get("excluded") or []
    }
    return (model or "").strip().lower() in excluded


def model_weight(model: str, governance: dict) -> float:
    weights = (governance.get("model_policy") or {}).get("weights") or {}
    value = weights.get((model or "").strip().lower(), 1.0)
    try:
        return float(value)
    except (TypeError, ValueError):
        return 1.0
