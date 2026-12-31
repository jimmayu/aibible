#!/usr/bin/env python3
"""Advance crowd-critique logistics without human babysitting.

Expires leases, recomputes consensus, queues maintainer revision and human
review, and plans the next pericope issues. This script never sets
approved and never calls a model.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from crowd_config import load_config  # noqa: E402
from crowd_consensus import aggregate_store  # noqa: E402
from validate_crowd_critique import (  # noqa: E402
    expire_leases,
    load_store,
    save_store,
    utc_now,
)

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_STATES = {"approved", "human_reviewed"}


def load_pericope_catalog(root: Path = ROOT) -> list[dict]:
    catalog = []
    folder = root / "data" / "pericopes"
    if not folder.is_dir():
        return catalog
    for path in sorted(folder.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        book_id = payload.get("book_id")
        draft_path = root / "data" / "bible" / f"{book_id}.json"
        if not draft_path.is_file():
            continue
        for pericope in payload.get("pericopes") or []:
            catalog.append(
                {
                    "book_id": book_id,
                    "book_name": payload.get("book_name") or book_id,
                    "pericope_id": pericope["pericope_id"],
                    "start": pericope["start"],
                    "end": pericope["end"],
                    "title": pericope.get("title") or pericope["pericope_id"],
                }
            )
    return catalog


def revision_exists(pericope_id: str, root: Path = ROOT) -> bool:
    return (root / "data" / "revisions" / f"{pericope_id}.json").is_file()


def ensure_bucket(store: dict, pericope_id: str) -> dict:
    return store["pericopes"].setdefault(
        pericope_id,
        {"accepted": [], "dedup_keys": [], "queue_state": "open_for_crowd"},
    )


def currently_open(store: dict) -> list[str]:
    opened = []
    for pericope_id, bucket in store.get("pericopes", {}).items():
        state = bucket.get("queue_state") or "open_for_crowd"
        if state == "open_for_crowd":
            opened.append(pericope_id)
    for pericope_id in store.get("open_pericopes") or []:
        if pericope_id not in opened:
            bucket = store.get("pericopes", {}).get(pericope_id) or {}
            if (bucket.get("queue_state") or "open_for_crowd") == "open_for_crowd":
                opened.append(pericope_id)
    return opened


def advance_queues(store: dict, config: dict, root: Path = ROOT) -> dict:
    aggregate_store(store, config)
    store["revision_queue"] = []
    store["human_queue"] = []
    store.setdefault("spot_check_queue", [])
    moved = []
    for pericope_id, bucket in store.get("pericopes", {}).items():
        state = bucket.get("queue_state") or "open_for_crowd"
        if state in FORBIDDEN_STATES:
            bucket["queue_state"] = "needs_human_review"
            state = "needs_human_review"
        consensus = (store.get("consensus") or {}).get(pericope_id) or {}
        accepted = bucket.get("accepted") or []
        if state == "open_for_crowd":
            if consensus.get("ready"):
                store["ready_count"] = int(store.get("ready_count") or 0) + 1
                bucket["queue_state"] = "needs_maintainer_revision"
                bucket["queue_reason"] = "consensus_ready"
                moved.append(pericope_id)
                every = int(config["spot_check_every_n_ready"])
                if every and store["ready_count"] % every == 0:
                    if pericope_id not in store["spot_check_queue"]:
                        store["spot_check_queue"].append(pericope_id)
            elif sum(1 for item in accepted if not item.get("trusted")) >= config[
                "pericope_critique_cap"
            ]:
                bucket["queue_state"] = "needs_human_review"
                bucket["queue_reason"] = "cap_reached_without_consensus"
                moved.append(pericope_id)
        if bucket.get("queue_state") == "needs_maintainer_revision":
            if revision_exists(pericope_id, root):
                bucket["queue_state"] = "needs_human_review"
                bucket["queue_reason"] = "maintainer_revision_present"
                moved.append(pericope_id)
            elif pericope_id not in store["revision_queue"]:
                store["revision_queue"].append(pericope_id)
        if bucket.get("queue_state") == "needs_human_review":
            if pericope_id not in store["human_queue"]:
                store["human_queue"].append(pericope_id)
        if bucket.get("queue_state") in FORBIDDEN_STATES:
            raise RuntimeError("crowd scheduler must never set approved")
    store["open_pericopes"] = currently_open(store)
    return {"moved": moved}


def load_draft_catalog(root: Path = ROOT) -> list[dict]:
    catalog = []
    folder = root / "data" / "pericopes"
    if not folder.is_dir():
        return catalog
    for path in sorted(folder.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        book_id = payload.get("book_id")
        draft_path = root / "data" / "bible" / f"{book_id}.json"
        source_path = root / "data" / "source" / "normalized" / f"{book_id}.json"
        if draft_path.is_file() or not source_path.is_file():
            continue
        for pericope in payload.get("pericopes") or []:
            catalog.append(
                {
                    "book_id": book_id,
                    "book_name": payload.get("book_name") or book_id,
                    "pericope_id": pericope["pericope_id"],
                    "start": pericope["start"],
                    "end": pericope["end"],
                    "title": pericope.get("title") or pericope["pericope_id"],
                    "kind": "draft",
                }
            )
    return catalog


def plan_next_draft_issues(store: dict, governance: dict, root: Path = ROOT) -> list[dict]:
    books = set(governance.get("drafting_books") or [])
    opened = [
        pericope_id
        for pericope_id, bucket in (store.get("drafts") or {}).items()
        if (bucket.get("queue_state") or "open_for_draft") == "open_for_draft"
    ]
    slots = int(governance.get("max_open_draft_pericopes") or 0) - len(opened)
    planned = []
    if slots <= 0:
        return planned
    known = set(store.get("drafts") or {})
    for item in load_draft_catalog(root):
        if item["book_id"] not in books:
            continue
        if item["pericope_id"] in known:
            continue
        planned.append(item)
        if len(planned) >= slots:
            break
    return planned


def mark_drafts_opened(store: dict, planned: list[dict]) -> None:
    for item in planned:
        store.setdefault("drafts", {}).setdefault(
            item["pericope_id"],
            {"accepted": [], "queue_state": "open_for_draft", "selection": None},
        )
        if item["pericope_id"] not in store.setdefault("draft_queue", []):
            store["draft_queue"].append(item["pericope_id"])


def plan_next_issues(store: dict, config: dict, root: Path = ROOT) -> list[dict]:
    catalog = load_pericope_catalog(root)
    opened = set(currently_open(store))
    known = set(store.get("pericopes") or {})
    slots = int(config["max_open_crowd_pericopes"]) - len(opened)
    planned = []
    if slots <= 0:
        return planned
    for item in catalog:
        pericope_id = item["pericope_id"]
        if pericope_id in opened or pericope_id in known:
            continue
        planned.append(item)
        if len(planned) >= slots:
            break
    return planned


def mark_opened(store: dict, planned: list[dict]) -> None:
    for item in planned:
        bucket = ensure_bucket(store, item["pericope_id"])
        bucket["queue_state"] = "open_for_crowd"
        if item["pericope_id"] not in store["open_pericopes"]:
            store["open_pericopes"].append(item["pericope_id"])


def run_schedule(
    store: dict,
    config: dict | None = None,
    now: datetime | None = None,
    root: Path = ROOT,
    open_planned: bool = False,
) -> dict:
    config = config or load_config()
    now = now or utc_now()
    expire_leases(store, now)
    advance = advance_queues(store, config, root)
    try:
        from crowd_draft import advance_draft_selection
        from governance_config import load_governance

        draft_moved = advance_draft_selection(store, load_governance(), config)
    except Exception:
        draft_moved = []
        raise
    planned = plan_next_issues(store, config, root)
    if open_planned:
        mark_opened(store, planned)
    report = {
        "expired_leases": sum(
            1 for lease in store.get("leases") or [] if lease.get("status") == "expired"
        ),
        "open_pericopes": list(store.get("open_pericopes") or []),
        "revision_queue": list(store.get("revision_queue") or []),
        "human_queue": list(store.get("human_queue") or []),
        "spot_check_queue": list(store.get("spot_check_queue") or []),
        "planned_issues": planned,
        "moved": advance["moved"] + draft_moved,
        "draft_moved": draft_moved,
        "model_calls": 0,
        "sets_approved": False,
        "needs_human": [
            "final approval and merge",
            "optional spot checks",
            "recording human decisions that train reputation",
        ],
        "needs_model_run": [
            "official maintainer draft before a pericope can open",
            "pinned maintainer revision after consensus is ready",
        ],
    }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--open-planned", action="store_true")
    args = parser.parse_args(argv)
    store = load_store(args.store)
    report = run_schedule(
        store,
        load_config(args.config),
        root=args.root,
        open_planned=args.open_planned,
    )
    save_store(args.store, store)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
