#!/usr/bin/env python3
"""Load trusted crowd-agent thresholds from docs/crowd_config.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = ROOT / "docs" / "crowd_config.json"

REQUIRED_NUMBERS = {
    "lease_hours": (1, 168),
    "pericope_critique_cap": (1, 80),
    "pericope_total_critique_cap": (1, 200),
    "max_open_crowd_pericopes": (1, 50),
    "submitter_leases_per_day": (1, 50),
    "submitter_critiques_per_day": (1, 50),
    "submitter_concurrent_leases": (1, 10),
    "submitter_critiques_per_passage": (1, 40),
    "trusted_concurrent_leases": (1, 20),
    "trusted_leases_per_day": (1, 80),
    "trusted_critiques_per_day": (1, 80),
    "trusted_critiques_per_passage": (1, 80),
    "min_critiques_for_consensus": (1, 50),
    "min_distinct_models": (1, 20),
    "min_independent_submitters": (2, 20),
    "coverage_fraction": (0.0, 1.0),
    "finding_overlap_min": (0.0, 1.0),
    "draft_overlap_min": (0.0, 1.0),
    "consensus_ready_score": (0.0, 1.0),
    "consensus_wait_score": (0.0, 1.0),
    "same_model_weight": (0.0, 1.0),
    "outlier_overlap_max": (0.0, 1.0),
    "outlier_weight": (0.0, 1.0),
    "new_submitter_reputation": (0.0, 1.0),
    "reputation_min": (0.0, 1.0),
    "reputation_max": (0.0, 1.0),
    "reputation_human_agree": (-1.0, 1.0),
    "reputation_human_disagree": (-1.0, 1.0),
    "spot_check_every_n_ready": (0, 1000),
}


class ConfigError(ValueError):
    """Trusted crowd config is missing or out of range."""


def load_config(path: Path | None = None) -> dict:
    config_path = path or DEFAULT_CONFIG_PATH
    data = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ConfigError("crowd config must be an object")
    if data.get("schema_version") != "1.1.0":
        raise ConfigError("crowd config schema_version must be 1.1.0")
    cleaned = {"schema_version": data.get("schema_version")}
    for key, (low, high) in REQUIRED_NUMBERS.items():
        if key not in data:
            raise ConfigError(f"crowd config missing {key}")
        value = data[key]
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ConfigError(f"{key} must be a number")
        if value < low or value > high:
            raise ConfigError(f"{key} must be between {low} and {high}")
        cleaned[key] = value
    if cleaned["consensus_wait_score"] > cleaned["consensus_ready_score"]:
        raise ConfigError("consensus_wait_score cannot exceed consensus_ready_score")
    if cleaned["reputation_min"] > cleaned["reputation_max"]:
        raise ConfigError("reputation_min cannot exceed reputation_max")
    if cleaned["min_critiques_for_consensus"] > cleaned["pericope_critique_cap"]:
        raise ConfigError("min_critiques_for_consensus cannot exceed the pericope cap")
    if cleaned["pericope_critique_cap"] > cleaned["pericope_total_critique_cap"]:
        raise ConfigError("outsider cap cannot exceed the total passage cap")
    trusted = data.get("trusted_submitters")
    if not isinstance(trusted, list) or not trusted:
        raise ConfigError("trusted_submitters must be a non-empty array")
    cleaned_trusted = []
    for index, item in enumerate(trusted):
        if not isinstance(item, dict):
            raise ConfigError(f"trusted_submitters[{index}] must be an object")
        login = item.get("login")
        github_id = item.get("github_id")
        if not isinstance(login, str) or not login:
            raise ConfigError(f"trusted_submitters[{index}].login is required")
        if not isinstance(github_id, int) or isinstance(github_id, bool) or github_id <= 0:
            raise ConfigError(f"trusted_submitters[{index}].github_id must be a positive integer")
        cleaned_trusted.append({"login": login, "github_id": github_id})
    cleaned["trusted_submitters"] = cleaned_trusted
    prefixes = data.get("model_routing_prefixes", ["ppq", "openrouter"])
    if not isinstance(prefixes, list) or not prefixes:
        raise ConfigError("model_routing_prefixes must be a non-empty array")
    cleaned_prefixes = []
    for index, prefix in enumerate(prefixes):
        if not isinstance(prefix, str) or not prefix.strip() or "/" in prefix:
            raise ConfigError(
                f"model_routing_prefixes[{index}] must be a bare routing name"
            )
        cleaned_prefixes.append(prefix.strip().lower())
    cleaned["model_routing_prefixes"] = cleaned_prefixes
    return cleaned


def normalize_model_id(model: str, config: dict | None = None) -> str:
    """Strip documented routing prefixes. Vendor and model names stay intact.

    Model names are self-reported. This only collapses a routing prefix such as
    ppq/ or openrouter/ so the same model is not counted twice. It does not
    merge different model names, and it cannot create extra diversity.
    """
    text = (model or "").strip().lower()
    prefixes = (config or {}).get("model_routing_prefixes") or ["ppq", "openrouter"]
    changed = True
    while changed and text:
        changed = False
        for prefix in prefixes:
            token = prefix.lower().rstrip("/") + "/"
            if text.startswith(token) and len(text) > len(token):
                text = text[len(token) :]
                changed = True
    return text


def is_trusted(config: dict, login: str, github_id: int | None) -> bool:
    """Trusted status comes from config and the event identity, never from submission text."""
    for item in config.get("trusted_submitters") or []:
        if github_id is not None:
            if int(github_id) == int(item["github_id"]):
                return True
        elif login and login == item["login"]:
            return True
    return False
