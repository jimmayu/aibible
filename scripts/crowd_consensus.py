#!/usr/bin/env python3
"""Aggregate crowd critiques into per-verse consensus scores.

This module uses only accepted critique records and later human decisions.
It never calls a model and never sets review status to approved.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from crowd_config import load_config  # noqa: E402
from validate_crowd_critique import load_store, save_store  # noqa: E402


def normalize_rendering(text: str) -> str:
    return " ".join(text.lower().split())


def token_set(text: str) -> set[str]:
    return {token for token in normalize_rendering(text).split() if token}


def overlap(left: str, right: str) -> float:
    a = token_set(left)
    b = token_set(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def reputation_for(store: dict, login: str, config: dict) -> float:
    record = (store.get("reputation") or {}).get(login) or {}
    score = record.get("score", config["new_submitter_reputation"])
    return max(config["reputation_min"], min(config["reputation_max"], float(score)))


def critique_weight(
    critique: dict,
    verse_critiques: list[dict],
    store: dict,
    config: dict,
    majority_rendering: str | None,
) -> tuple[float, bool]:
    login = critique.get("submitter") or ""
    model = ((critique.get("agent") or {}).get("model") or "").lower()
    weight = reputation_for(store, login, config)
    same_model = sum(
        1
        for other in verse_critiques
        if ((other.get("agent") or {}).get("model") or "").lower() == model
    )
    if same_model > 1:
        weight *= config["same_model_weight"]
    outlier = False
    if majority_rendering:
        if overlap(critique.get("proposed_rendering") or "", majority_rendering) <= config[
            "outlier_overlap_max"
        ]:
            outlier = True
            weight *= config["outlier_weight"]
    return weight, outlier


def score_verse(verse_ref: str, critiques: list[dict], store: dict, config: dict) -> dict:
    clusters: dict[str, list[dict]] = {}
    for critique in critiques:
        key = normalize_rendering(critique.get("proposed_rendering") or "")
        clusters.setdefault(key, []).append(critique)
    majority_key = ""
    majority_count = -1
    for key, members in clusters.items():
        if len(members) > majority_count:
            majority_key = key
            majority_count = len(members)
    majority_rendering = critiques[0]["proposed_rendering"] if critiques else ""
    if majority_key:
        majority_rendering = clusters[majority_key][0]["proposed_rendering"]

    weighted_majority = 0.0
    weighted_total = 0.0
    outliers = []
    models = set()
    for critique in critiques:
        models.add(((critique.get("agent") or {}).get("model") or "").lower())
        weight, outlier = critique_weight(
            critique, critiques, store, config, majority_rendering
        )
        weighted_total += weight
        if normalize_rendering(critique.get("proposed_rendering") or "") == majority_key:
            weighted_majority += weight
        if outlier:
            outliers.append(critique.get("dedup_key"))
    if len(critiques) < 2 or weighted_total == 0:
        score = 0.0
    else:
        score = weighted_majority / weighted_total
    return {
        "verse_ref": verse_ref,
        "critique_count": len(critiques),
        "distinct_models": len(models),
        "majority_rendering": majority_rendering,
        "score": round(score, 4),
        "outlier_keys": outliers,
    }


def score_pericope(pericope_id: str, bucket: dict, store: dict, config: dict) -> dict:
    accepted = bucket.get("accepted") or []
    by_verse: dict[str, list[dict]] = {}
    models = set()
    for critique in accepted:
        by_verse.setdefault(critique["verse_ref"], []).append(critique)
        models.add(((critique.get("agent") or {}).get("model") or "").lower())
    verses = [
        score_verse(verse_ref, items, store, config)
        for verse_ref, items in sorted(by_verse.items())
    ]
    scored = [verse["score"] for verse in verses if verse["critique_count"] >= 2]
    if scored:
        pericope_score = sum(scored) / len(scored)
    else:
        pericope_score = 0.0
    ready = (
        len(accepted) >= config["min_critiques_for_consensus"]
        and len(models) >= config["min_distinct_models"]
        and pericope_score >= config["consensus_ready_score"]
    )
    return {
        "pericope_id": pericope_id,
        "critique_count": len(accepted),
        "distinct_models": len(models),
        "score": round(pericope_score, 4),
        "ready": ready,
        "verses": verses,
    }


def clamp_reputation(score: float, config: dict) -> float:
    return max(config["reputation_min"], min(config["reputation_max"], score))


def record_human_decision(
    store: dict,
    verse_ref: str,
    accepted_rendering: str,
    config: dict | None = None,
) -> dict:
    """Update reputation from a later human decision. Does not set approved."""
    config = config or load_config()
    store.setdefault("reputation", {})
    target = normalize_rendering(accepted_rendering)
    updated = []
    for bucket in (store.get("pericopes") or {}).values():
        for critique in bucket.get("accepted") or []:
            if critique.get("verse_ref") != verse_ref:
                continue
            login = critique.get("submitter") or ""
            record = store["reputation"].setdefault(
                login,
                {
                    "score": config["new_submitter_reputation"],
                    "decisions": 0,
                    "agrees": 0,
                },
            )
            agreed = normalize_rendering(critique.get("proposed_rendering") or "") == target
            delta = (
                config["reputation_human_agree"]
                if agreed
                else config["reputation_human_disagree"]
            )
            record["score"] = clamp_reputation(float(record["score"]) + delta, config)
            record["decisions"] = int(record["decisions"]) + 1
            if agreed:
                record["agrees"] = int(record["agrees"]) + 1
            updated.append({"login": login, "agreed": agreed, "score": record["score"]})
    return {"verse_ref": verse_ref, "updated": updated, "review_status_changed": False}


def aggregate_store(store: dict, config: dict | None = None) -> dict:
    config = config or load_config()
    store.setdefault("consensus", {})
    for pericope_id, bucket in (store.get("pericopes") or {}).items():
        store["consensus"][pericope_id] = score_pericope(
            pericope_id, bucket, store, config
        )
    return store["consensus"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--record-verse")
    parser.add_argument("--accepted-rendering")
    args = parser.parse_args(argv)
    config = load_config(args.config)
    store = load_store(args.store)
    if args.record_verse:
        if not args.accepted_rendering:
            print("accepted rendering is required", file=sys.stderr)
            return 1
        result = record_human_decision(
            store, args.record_verse, args.accepted_rendering, config
        )
        save_store(args.store, store)
        print(json.dumps(result, indent=2))
        return 0
    consensus = aggregate_store(store, config)
    save_store(args.store, store)
    print(json.dumps(consensus, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
