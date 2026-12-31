#!/usr/bin/env python3
"""Run the crowd scheduler against the crowd-critiques branch.

Checks out nothing untrusted. Reads trusted config from the default
branch, updates the store as data, and may open the next labeled issues.
Never calls a model and never sets approved.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from crowd_config import load_config  # noqa: E402
from crowd_issue import bot_opened_crowd_issue, draft_issue_body, issue_body  # noqa: E402
from crowd_scheduler import (  # noqa: E402
    load_pericope_catalog,
    mark_drafts_opened,
    mark_opened,
    plan_next_draft_issues,
    run_schedule,
)
from governance_config import load_governance  # noqa: E402
from crowd_action import issue_bootstrap, issue_pericope, plan_from_event  # noqa: E402
from crowd_tasks import BOOTSTRAP_LABEL, bootstrap_issue, bootstrap_issue_body  # noqa: E402
from crowd_workflow import (  # noqa: E402
    BRANCH,
    GitHubError,
    api_request,
    comment_for_plan,
    ensure_branch,
    post_comment,
    ensure_audit_branch,
    publish_audit_events,
    publish_task_index,
    read_store,
    write_store,
)
from validate_crowd_critique import load_store, save_store  # noqa: E402

API = "https://api.github.com"


def list_open_issues(repo: str, token: str) -> list[dict]:
    issues = []
    page = 1
    while page <= 10:
        status, payload = api_request(
            "GET",
            f"{API}/repos/{repo}/issues?state=open&per_page=100&page={page}",
            token,
        )
        if status != 200 or not isinstance(payload, list):
            raise GitHubError("cannot list issues")
        issues.extend(item for item in payload if "pull_request" not in item)
        if len(payload) < 100:
            break
        page += 1
    return issues


def crowd_comment_issue(issue: dict) -> bool:
    return bool(issue_pericope(issue) or issue_bootstrap(issue))


def issue_has_pericope(issue: dict, pericope_id: str) -> bool:
    labels = issue.get("labels") or []
    names = []
    for label in labels:
        if isinstance(label, dict):
            names.append(label.get("name") or "")
        else:
            names.append(str(label))
    return f"pericope:{pericope_id}" in names


def open_issue(repo: str, token: str, item: dict) -> None:
    body = issue_body(item)
    status, result = api_request(
        "POST",
        f"{API}/repos/{repo}/issues",
        token,
        {
            "title": (
                f"{item['pericope_id']} {item['book_name']} "
                f"{item['start']}-{item['end']}: {item['title']}"
            ),
            "body": body,
            "labels": [
                "needs-crowd-critique",
                f"book:{item['book_id']}",
                f"pericope:{item['pericope_id']}",
            ],
        },
    )
    if status not in {200, 201}:
        raise GitHubError(f"cannot open issue for {item['pericope_id']}: {result}")


def open_draft_issue(repo: str, token: str, item: dict) -> None:
    status, result = api_request(
        "POST",
        f"{API}/repos/{repo}/issues",
        token,
        {
            "title": (
                f"{item['pericope_id']} {item['book_name']} "
                f"{item['start']}-{item['end']}: {item['title']}"
            ),
            "body": draft_issue_body(item),
            "labels": [
                "needs-crowd-draft",
                f"book:{item['book_id']}",
                f"pericope:{item['pericope_id']}",
            ],
        },
    )
    if status not in {200, 201}:
        raise GitHubError(f"cannot open draft issue for {item['pericope_id']}: {result}")


def relabel_issue(repo: str, token: str, issue_number: int, add: list[str], remove: list[str]) -> None:
    for label in remove:
        api_request(
            "DELETE",
            f"{API}/repos/{repo}/issues/{issue_number}/labels/{label}",
            token,
        )
    if add:
        status, result = api_request(
            "POST",
            f"{API}/repos/{repo}/issues/{issue_number}/labels",
            token,
            {"labels": add},
        )
        if status not in {200, 201}:
            raise GitHubError(f"cannot add labels: {result}")


def list_issue_comments(repo: str, token: str, issue_number: int) -> list[dict]:
    comments = []
    page = 1
    while page <= 10:
        status, payload = api_request(
            "GET",
            (
                f"{API}/repos/{repo}/issues/{int(issue_number)}/comments"
                f"?per_page=100&page={page}"
            ),
            token,
        )
        if status != 200 or not isinstance(payload, list):
            raise GitHubError(f"cannot list comments for issue {issue_number}")
        comments.extend(payload)
        if len(payload) < 100:
            break
        page += 1
    return comments


def _comment_login(comment: dict) -> str:
    return ((comment.get("user") or {}).get("login") or "")


def _parse_crowd_comment(comment: dict) -> tuple[str, dict | None]:
    from validate_crowd_critique import parse_comment

    try:
        return parse_comment(comment.get("body") or "")
    except Exception:  # noqa: BLE001
        return "none", None


def _comment_sort_key(comment: dict) -> tuple[str, int]:
    return (comment.get("created_at") or "", int(comment.get("id") or 0))


def mark_legacy_comments_recorded(store: dict, issues: list[dict]) -> set[int]:
    """Bind comments handled before processed_comments and comment_id existed.

    A recorded lease or critique is matched to the latest compatible comment
    posted at or before the grant or accept time. Earlier missed comments stay
    unmatched so reconciliation can still process them.
    """
    comments = []
    for issue in issues:
        if not crowd_comment_issue(issue):
            continue
        for comment in issue.get("comments_data") or []:
            if ((comment.get("user") or {}).get("type") == "Bot"):
                continue
            comments.append((issue, comment))

    claimed: set[int] = set()

    def claim(comment_id: int) -> None:
        claimed.add(comment_id)

    for lease in store.get("leases") or []:
        if lease.get("comment_id") is not None:
            continue
        granted = lease.get("granted_at") or ""
        model = ((lease.get("agent") or {}).get("model") or "")
        candidates = []
        for issue, comment in comments:
            comment_id = comment.get("id")
            if not isinstance(comment_id, int) or comment_id in claimed:
                continue
            created = comment.get("created_at") or ""
            if created and granted and created > granted:
                continue
            action, payload = _parse_crowd_comment(comment)
            if action != "lease" or not payload:
                continue
            if _comment_login(comment) != lease.get("login"):
                continue
            if payload.get("pericope_id") != lease.get("pericope_id"):
                continue
            if ((payload.get("agent") or {}).get("model") or "") != model:
                continue
            candidates.append(comment)
        if not candidates:
            continue
        chosen = max(candidates, key=_comment_sort_key)
        lease["comment_id"] = chosen["id"]
        claim(chosen["id"])

    for pericope_id, bucket in (store.get("pericopes") or {}).items():
        for critique in bucket.get("accepted") or []:
            if critique.get("comment_id") is not None:
                continue
            accepted_at = critique.get("accepted_at") or ""
            candidates = []
            for issue, comment in comments:
                comment_id = comment.get("id")
                if not isinstance(comment_id, int) or comment_id in claimed:
                    continue
                created = comment.get("created_at") or ""
                if created and accepted_at and created > accepted_at:
                    continue
                action, payload = _parse_crowd_comment(comment)
                if action != "critique" or not payload:
                    continue
                if _comment_login(comment) != critique.get("submitter"):
                    continue
                if (payload.get("pericope_id") or issue_pericope(issue)) != pericope_id:
                    continue
                if payload.get("lease_id") != critique.get("lease_id"):
                    continue
                if payload.get("verse_ref") != critique.get("verse_ref"):
                    continue
                if payload.get("proposed_rendering") != critique.get(
                    "proposed_rendering"
                ):
                    continue
                candidates.append(comment)
            if not candidates:
                continue
            chosen = max(candidates, key=_comment_sort_key)
            critique["comment_id"] = chosen["id"]
            claim(chosen["id"])
    return claimed


def mark_processed(store: dict, comment_id: int) -> None:
    processed = store.setdefault("processed_comments", [])
    if comment_id not in processed:
        processed.append(comment_id)


def reconcile_unprocessed_comments(
    repo: str, token: str, store: dict, issues: list[dict]
) -> list[dict]:
    """Process crowd comments whose workflow run never recorded them."""
    prepared = []
    for issue in issues:
        if not crowd_comment_issue(issue):
            prepared.append(issue)
            continue
        comments = issue.get("comments_data")
        if comments is None:
            comments = list_issue_comments(repo, token, int(issue["number"]))
        copied = dict(issue)
        copied["comments_data"] = comments
        prepared.append(copied)
    processed = set(store.get("processed_comments") or [])
    legacy_ids = mark_legacy_comments_recorded(store, prepared)
    plans = []
    for issue in prepared:
        if not crowd_comment_issue(issue):
            continue
        comments = issue.get("comments_data") or []
        for comment in sorted(comments, key=lambda item: int(item.get("id") or 0)):
            comment_id = comment.get("id")
            if not isinstance(comment_id, int) or comment_id in processed:
                continue
            if ((comment.get("user") or {}).get("type") == "Bot"):
                mark_processed(store, comment_id)
                processed.add(comment_id)
                continue
            if comment_id in legacy_ids:
                mark_processed(store, comment_id)
                processed.add(comment_id)
                continue
            plan = plan_from_event({"issue": issue, "comment": comment}, store)
            plan["issue_number"] = issue.get("number")
            if plan.get("action") != "ignore":
                plans.append(plan)
            processed = set(store.get("processed_comments") or [])
    return plans


def announce_saved_plans(repo: str, token: str, plans: list[dict]) -> None:
    for plan in plans:
        if plan.get("replay"):
            continue
        body = comment_for_plan(plan)
        if body and plan.get("issue_number"):
            post_comment(repo, token, int(plan["issue_number"]), body)


def refresh_issue_bodies(repo: str, token: str, issues: list[dict]) -> list[int]:
    catalog = {item["pericope_id"]: item for item in load_pericope_catalog()}
    refreshed = []
    for issue in issues:
        if not bot_opened_crowd_issue(issue):
            continue
        pericope_id = None
        for label in issue.get("labels") or []:
            name = label.get("name") if isinstance(label, dict) else str(label)
            if name.startswith("pericope:"):
                pericope_id = name.split(":", 1)[1]
        item = catalog.get(pericope_id or "")
        if not item:
            continue
        body = issue_body(item)
        if (issue.get("body") or "") == body:
            continue
        status, result = api_request(
            "PATCH",
            f"{API}/repos/{repo}/issues/{int(issue['number'])}",
            token,
            {"body": body},
        )
        if status not in {200, 201}:
            raise GitHubError(f"cannot refresh issue {issue['number']}: {result}")
        refreshed.append(int(issue["number"]))
    return refreshed


def ensure_bootstrap_issue(repo: str, token: str, issues: list[dict]) -> dict | None:
    existing = bootstrap_issue(issues)
    if existing:
        body = bootstrap_issue_body()
        if (existing.get("body") or "") != body and isinstance(existing.get("number"), int):
            status, result = api_request(
                "PATCH",
                f"{API}/repos/{repo}/issues/{int(existing['number'])}",
                token,
                {"body": body},
            )
            if status not in {200, 201}:
                raise GitHubError(f"cannot refresh bootstrap issue: {result}")
        return existing
    status, result = api_request(
        "POST",
        f"{API}/repos/{repo}/issues",
        token,
        {
            "title": "Crowd bootstrap: request any open task",
            "body": bootstrap_issue_body(),
            "labels": [BOOTSTRAP_LABEL],
        },
    )
    if status not in {200, 201}:
        raise GitHubError(f"cannot open bootstrap issue: {result}")
    return result if isinstance(result, dict) else None


def sync_issue_labels(repo: str, token: str, store: dict) -> None:
    issues = list_open_issues(repo, token)
    for issue in issues:
        labels = []
        for label in issue.get("labels") or []:
            labels.append(label.get("name") if isinstance(label, dict) else str(label))
        pericope_id = None
        for name in labels:
            if name.startswith("pericope:"):
                pericope_id = name.split(":", 1)[1]
        if not pericope_id:
            continue
        bucket = (store.get("pericopes") or {}).get(pericope_id) or {}
        state = bucket.get("queue_state")
        number = int(issue["number"])
        if state == "needs_maintainer_revision":
            relabel_issue(
                repo,
                token,
                number,
                ["needs-maintainer-revision"],
                ["needs-crowd-critique"],
            )
        elif state == "needs_human_review":
            relabel_issue(
                repo,
                token,
                number,
                ["needs-human-review"],
                ["needs-crowd-critique", "needs-maintainer-revision"],
            )


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    default_branch = os.environ.get("DEFAULT_BRANCH") or "main"
    if not token or not repo:
        print("GITHUB_TOKEN and GITHUB_REPOSITORY are required", file=sys.stderr)
        return 1
    workdir = Path("/tmp/mabt-crowd-scheduler")
    workdir.mkdir(parents=True, exist_ok=True)
    store_path = workdir / "store.json"
    try:
        ensure_branch(repo, token, default_branch)
        ensure_audit_branch(repo, token, default_branch)
        read_store(repo, token, store_path)
        store = load_store(store_path)
        config = load_config()
        existing = list_open_issues(repo, token)
        reconciled = reconcile_unprocessed_comments(repo, token, store, existing)
        report = run_schedule(store, config, open_planned=False)
        existing = list_open_issues(repo, token)
        opened = []
        for item in report["planned_issues"]:
            if any(issue_has_pericope(issue, item["pericope_id"]) for issue in existing):
                mark_opened(store, [item])
                continue
            open_issue(repo, token, item)
            opened.append(item)
        mark_opened(store, opened)
        report = run_schedule(store, config, open_planned=False)
        governance = load_governance()
        draft_plan = plan_next_draft_issues(store, governance)
        opened_drafts = []
        for item in draft_plan:
            if any(issue_has_pericope(issue, item["pericope_id"]) for issue in existing):
                opened_drafts.append(item)
                continue
            open_draft_issue(repo, token, item)
            opened_drafts.append(item)
        mark_drafts_opened(store, opened_drafts)
        report["planned_draft_issues"] = draft_plan
        current_issues = list_open_issues(repo, token)
        refresh_issue_bodies(repo, token, current_issues)
        sync_issue_labels(repo, token, store)
        bootstrap = ensure_bootstrap_issue(repo, token, current_issues)
        if bootstrap and not any(
            issue.get("number") == bootstrap.get("number") for issue in current_issues
        ):
            current_issues.append(bootstrap)
        save_store(store_path, store)
        last_error = None
        saved_plans = list(reconciled)
        for _attempt in range(5):
            try:
                write_store(repo, token, store_path, "Advance crowd critique queues")
                last_error = None
                break
            except GitHubError as exc:
                last_error = exc
                if "409" not in str(exc) and "sha" not in str(exc).lower():
                    raise
                read_store(repo, token, store_path)
                store = load_store(store_path)
                existing = list_open_issues(repo, token)
                saved_plans = reconcile_unprocessed_comments(
                    repo, token, store, existing
                )
                report = run_schedule(store, config, open_planned=False)
                existing = list_open_issues(repo, token)
                opened = []
                for item in report["planned_issues"]:
                    if any(
                        issue_has_pericope(issue, item["pericope_id"])
                        for issue in existing
                    ):
                        opened.append(item)
                mark_opened(store, opened)
                report = run_schedule(store, config, open_planned=False)
                save_store(store_path, store)
        if last_error is not None:
            raise last_error
        appended = publish_audit_events(repo, token, store, workdir)
        if appended:
            save_store(store_path, store)
            write_store(repo, token, store_path, "Clear published crowd audit events")
        publish_task_index(
            repo,
            token,
            store,
            issues=list_open_issues(repo, token),
            workdir=workdir,
        )
        announce_saved_plans(repo, token, saved_plans)
    except Exception as exc:  # noqa: BLE001
        print(f"crowd scheduler failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    print(f"store branch: {BRANCH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
