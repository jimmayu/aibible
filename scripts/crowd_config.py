#!/usr/bin/env python3
"""Load trusted crowd-agent thresholds from docs/crowd_config.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = ROOT / "docs" / "crowd_config.json"

REQUIRED_NUMBERS = {
    "lease_hours": (1, 168),
    "pericope_critique_cap": (1, 50),
    "max_open_crowd_pericopes": (1, 50),
    "submitter_leases_per_day": (1, 50),
    "submitter_critiques_per_day": (1, 50),
    "min_critiques_for_consensus": (1, 50),
    "min_distinct_models": (1, 20),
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
    if data.get("schema_version") != "1.0.0":
        raise ConfigError("crowd config schema_version must be 1.0.0")
    cleaned = {"schema_version": "1.0.0"}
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
    return cleaned
