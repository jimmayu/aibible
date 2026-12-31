#!/usr/bin/env python3
"""Least-privilege handler for crowd-critique issue comments.

Reads the GitHub event from disk, treats comment text as data, and never
checks out or executes submission content. Accepted records are written
through the GitHub API by a separate workflow step after this script
emits a plan file.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from crowd_config import load_config  # noqa: E402
from crowd_scheduler import run_schedule  # noqa: E402
from crowd_tasks import ANY_PERICOPE, BOOTSTRAP_LABEL, issue_is_bot, issue_labels  # noqa: E402
from validate_crowd_critique import (  # noqa: E402
    ValidationError,
    load_store,
    process_comment,
    save_store,
)

PERICOPE_LABEL_PREFIX = "pericope:"
OPEN_LABEL = "needs-crowd-critique"
DRAFT_LABEL = "needs-crowd-draft"


def load_event(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def issue_bootstrap(issue: dict) -> bool:
    return issue_is_bot(issue) and BOOTSTRAP_LABEL in issue_labels(issue)


def issue_pericope(issue: dict) -> str | None:
    labels = issue.get("labels") or []
    names = []
    for label in labels:
        if isinstance(label, dict):
            names.append(label.get("name") or "")
        else:
            names.append(str(label))
    if OPEN_LABEL not in names and DRAFT_LABEL not in names:
        return None
    for name in names:
        if name.startswith(PERICOPE_LABEL_PREFIX):
            return name[len(PERICOPE_LABEL_PREFIX) :]
    return None


def plan_from_event(event: dict, store: dict) -> dict:
    comment = event.get("comment") or {}
    issue = event.get("issue") or {}
    user = comment.get("user") or {}
    login = user.get("login") or ""
    github_id = user.get("id")
    if not isinstance(github_id, int):
        github_id = None
    comment_id = comment.get("id")
    if not isinstance(comment_id, int):
        comment_id = None
    body = comment.get("body") or ""
    if comment.get("user", {}).get("type") == "Bot":
        return {"action": "ignore", "reason": "bot comment"}
    if not login:
        return {"action": "reject", "reason": "missing GitHub login"}
    bootstrap = issue_bootstrap(issue)
    pericope_id = ANY_PERICOPE if bootstrap else issue_pericope(issue)
    if not pericope_id:
        return {"action": "ignore", "reason": "issue is not an open crowd task"}
    try:
        result = process_comment(
            store,
            body,
            login,
            expected_pericope=pericope_id,
            config=load_config(),
            github_id=github_id,
            comment_id=comment_id,
        )
        if result.get("action") in {"critique", "draft"}:
            run_schedule(store, load_config())
    except ValidationError as exc:
        if comment_id is not None and comment_id not in (store.get("processed_comments") or []):
            store.setdefault("processed_comments", []).append(comment_id)
        return {
            "action": "reject",
            "reason": str(exc),
            "issue_number": issue.get("number"),
            "login": login,
            "comment_id": comment_id,
        }
    result["issue_number"] = issue.get("number")
    result["login"] = login
    if result.get("action") == "lease":
        result["pericope_id"] = (result.get("lease") or {}).get("pericope_id") or pericope_id
    else:
        result["pericope_id"] = pericope_id
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", type=Path, required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    args = parser.parse_args(argv)

    event = load_event(args.event)
    store = load_store(args.store)
    plan = plan_from_event(event, store)
    if plan.get("action") in {"lease", "critique"}:
        save_store(args.store, store)
    args.plan.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"action": plan.get("action"), "reason": plan.get("reason")}, indent=2))
    return 0


if __name__ == "__main__":
    # GITHUB_EVENT_PATH is read by the workflow and passed as --event.
    # This process never shells out with comment text.
    os.environ.setdefault("PYTHONSAFEPATH", "1")
    sys.exit(main())
