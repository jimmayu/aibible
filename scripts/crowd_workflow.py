#!/usr/bin/env python3
"""Apply a crowd-critique plan through the GitHub API.

The workflow checks out only the default branch. This script reads the
event file, loads the critique store from the crowd-critiques branch as
data, and writes back validated JSON. It never executes comment text.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from crowd_action import plan_from_event  # noqa: E402
from validate_crowd_critique import empty_store, load_store, save_store  # noqa: E402

STORE_PATH = "data/crowd-critiques/store.json"
INDEX_PATH = "data/crowd-critiques/tasks.json"
BRANCH = "crowd-critiques"
AUDIT_BRANCH = "audit-log"
AUDIT_PATH = "data/audit/log.jsonl"
API = "https://api.github.com"


class GitHubError(Exception):
    pass


def api_request(method: str, url: str, token: str, payload: dict | None = None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Accept", "application/vnd.github+json")
    request.add_header("Authorization", f"Bearer {token}")
    request.add_header("X-GitHub-Api-Version", "2022-11-28")
    if payload is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request) as response:
            body = response.read().decode("utf-8")
            return response.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"message": body}
        parsed = dict(parsed)
        parsed["status"] = exc.code
        return exc.code, parsed


def ensure_branch(repo: str, token: str, default_branch: str) -> None:
    status, _ = api_request("GET", f"{API}/repos/{repo}/git/ref/heads/{BRANCH}", token)
    if status == 200:
        return
    status, ref = api_request(
        "GET", f"{API}/repos/{repo}/git/ref/heads/{default_branch}", token
    )
    if status != 200:
        raise GitHubError("cannot read default branch ref")
    sha = ref["object"]["sha"]
    status, created = api_request(
        "POST",
        f"{API}/repos/{repo}/git/refs",
        token,
        {"ref": f"refs/heads/{BRANCH}", "sha": sha},
    )
    if status not in {200, 201}:
        raise GitHubError(f"cannot create {BRANCH}: {created}")


def read_store(repo: str, token: str, local_path: Path) -> None:
    status, payload = api_request(
        "GET",
        f"{API}/repos/{repo}/contents/{STORE_PATH}?ref={BRANCH}",
        token,
    )
    if status == 404:
        save_store(local_path, empty_store())
        return
    if status != 200:
        raise GitHubError("cannot read critique store")
    content = base64.b64decode(payload["content"]).decode("utf-8")
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_text(content, encoding="utf-8")
    load_store(local_path)


def write_branch_file(
    repo: str, token: str, remote_path: str, local_path: Path, message: str
) -> None:
    from charter_guard import assert_workflow_write

    assert_workflow_write(remote_path)
    status, payload = api_request(
        "GET",
        f"{API}/repos/{repo}/contents/{remote_path}?ref={BRANCH}",
        token,
    )
    body = {
        "message": message,
        "content": base64.b64encode(local_path.read_bytes()).decode("ascii"),
        "branch": BRANCH,
    }
    if status == 200:
        body["sha"] = payload["sha"]
    status, result = api_request(
        "PUT",
        f"{API}/repos/{repo}/contents/{remote_path}",
        token,
        body,
    )
    if status not in {200, 201}:
        raise GitHubError(f"cannot write {remote_path} ({status}): {result}")


def write_store(repo: str, token: str, local_path: Path, message: str) -> None:
    write_branch_file(repo, token, STORE_PATH, local_path, message)


def read_branch_file(repo: str, token: str, remote_path: str) -> str | None:
    status, payload = api_request(
        "GET",
        f"{API}/repos/{repo}/contents/{remote_path}?ref={BRANCH}",
        token,
    )
    if status == 404:
        return None
    if status != 200:
        raise GitHubError(f"cannot read {remote_path}")
    return base64.b64decode(payload["content"]).decode("utf-8")


def ensure_audit_branch(repo: str, token: str, default_branch: str) -> None:
    status, _ = api_request(
        "GET", f"{API}/repos/{repo}/git/ref/heads/{AUDIT_BRANCH}", token
    )
    if status == 200:
        return
    status, ref = api_request(
        "GET", f"{API}/repos/{repo}/git/ref/heads/{default_branch}", token
    )
    if status != 200:
        raise GitHubError("cannot read default branch ref")
    sha = ref["object"]["sha"]
    status, created = api_request(
        "POST",
        f"{API}/repos/{repo}/git/refs",
        token,
        {"ref": f"refs/heads/{AUDIT_BRANCH}", "sha": sha},
    )
    if status not in {200, 201}:
        raise GitHubError(f"cannot create {AUDIT_BRANCH}: {created}")


def publish_audit_events(repo: str, token: str, store: dict, workdir: Path) -> int:
    """Append pending audit events to the audit-log branch. Never edits old events."""
    from audit_log import append_event, genesis_event, load_events, verify_events, write_events
    from charter_guard import assert_workflow_write

    pending = list(store.get("pending_audit") or [])
    if not pending:
        return 0
    assert_workflow_write(AUDIT_PATH)
    status, payload = api_request(
        "GET",
        f"{API}/repos/{repo}/contents/{AUDIT_PATH}?ref={AUDIT_BRANCH}",
        token,
    )
    local_path = workdir / "audit-log.jsonl"
    if status == 404:
        write_events(local_path, [genesis_event()])
    elif status == 200:
        local_path.write_text(
            base64.b64decode(payload["content"]).decode("utf-8"), encoding="utf-8"
        )
    else:
        raise GitHubError("cannot read audit log")
    events = load_events(local_path)
    if not events:
        events = [genesis_event()]
    for event in pending:
        append_event(events, event)
    verify_events(events)
    write_events(local_path, events)
    body = {
        "message": "Append crowd audit events",
        "content": base64.b64encode(local_path.read_bytes()).decode("ascii"),
        "branch": AUDIT_BRANCH,
    }
    if status == 200:
        body["sha"] = payload["sha"]
    status, result = api_request(
        "PUT",
        f"{API}/repos/{repo}/contents/{AUDIT_PATH}",
        token,
        body,
    )
    if status not in {200, 201}:
        raise GitHubError(f"cannot append audit log ({status}): {result}")
    store["pending_audit"] = []
    return len(pending)


def publish_task_index(
    repo: str,
    token: str,
    store: dict,
    issues: list[dict] | None = None,
    workdir: Path | None = None,
) -> bool:
    """Write the convenience index. Returns True when the branch file changed."""
    from crowd_config import load_config
    from crowd_tasks import build_task_index, comparable_index, index_bytes

    index = build_task_index(store, load_config(), issues=issues)
    encoded = index_bytes(index)
    current = read_branch_file(repo, token, INDEX_PATH)
    if current:
        try:
            previous = json.loads(current)
        except json.JSONDecodeError:
            previous = None
        if isinstance(previous, dict) and comparable_index(previous) == comparable_index(index):
            return False
    folder = workdir or Path("/tmp/mabt-crowd")
    folder.mkdir(parents=True, exist_ok=True)
    local_path = folder / "tasks.json"
    local_path.write_bytes(encoded)
    write_branch_file(repo, token, INDEX_PATH, local_path, "Publish crowd task index")
    return True


def post_comment(repo: str, token: str, issue_number: int, body: str) -> None:
    status, result = api_request(
        "POST",
        f"{API}/repos/{repo}/issues/{issue_number}/comments",
        token,
        {"body": body},
    )
    if status not in {200, 201}:
        raise GitHubError(f"cannot comment on issue: {result}")


def comment_for_plan(plan: dict) -> str | None:
    action = plan.get("action")
    if action == "ignore":
        return None
    if action == "reject":
        reason = plan.get("reason") or "submission rejected"
        return (
            "Crowd submission rejected.\n\n"
            f"Reason: {reason}\n\n"
            "The comment was treated as data. No review status changed."
        )
    if action == "lease":
        lease = plan["lease"]
        request = lease.get("client_request_id")
        request_line = (
            f"Client request `{request}`.\n" if request else ""
        )
        assigned = ""
        if plan.get("assigned_from_any"):
            verse = plan.get("suggested_verse") or ""
            verse_line = f"Suggested verse `{verse}`.\n" if verse else ""
            assigned = (
                f"Assigned from `any`.\n{verse_line}"
                f"Submit the critique on the open issue labeled "
                f"`pericope:{lease['pericope_id']}`.\n"
            )
        return (
            f"Lease `{lease['lease_id']}` granted for `{lease['pericope_id']}`.\n\n"
            f"{request_line}"
            f"{assigned}"
            f"Expires at `{lease['expires_at']}`.\n"
            "Submit one fenced JSON critique that cites this lease id."
        )
    if action == "draft":
        draft = plan["draft"]
        extra = ""
        if draft.get("locked_escalations"):
            extra = " A locked-term miss was escalated to the maintainer.\n"
        return (
            f"Draft accepted for `{draft['pericope_id']}` "
            f"under lease `{draft['lease_id']}`.\n\n"
            f"{extra}"
            "This is a candidate draft only. A logged selection is not approved."
        )
    critique = plan["critique"]
    return (
        f"Critique accepted for `{critique['verse_ref']}` "
        f"under lease `{critique['lease_id']}`.\n\n"
        "This is a consensus signal only. Review status is unchanged."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", type=Path, required=True)
    parser.add_argument("--workdir", type=Path, default=Path("/tmp/mabt-crowd"))
    args = parser.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    default_branch = os.environ.get("DEFAULT_BRANCH") or "main"
    if not token or not repo:
        print("GITHUB_TOKEN and GITHUB_REPOSITORY are required", file=sys.stderr)
        return 1

    event = json.loads(args.event.read_text(encoding="utf-8"))
    args.workdir.mkdir(parents=True, exist_ok=True)
    store_path = args.workdir / "store.json"

    try:
        ensure_branch(repo, token, default_branch)
        plan = {"action": "ignore"}
        last_error = None
        for _attempt in range(5):
            read_store(repo, token, store_path)
            store = load_store(store_path)
            plan = plan_from_event(event, store)
            if plan.get("action") not in {"lease", "critique", "draft", "reject"}:
                break
            if plan.get("action") == "reject" and plan.get("comment_id") is None:
                break
            save_store(store_path, store)
            try:
                write_store(
                    repo,
                    token,
                    store_path,
                    f"Record crowd {plan['action']} for {plan.get('pericope_id')}",
                )
                last_error = None
                break
            except GitHubError as exc:
                last_error = exc
                if "409" not in str(exc) and "sha" not in str(exc).lower():
                    raise
        if last_error is not None:
            raise last_error
        if plan.get("action") in {"lease", "critique", "draft", "reject"}:
            try:
                publish_task_index(repo, token, load_store(store_path), workdir=args.workdir)
            except Exception as exc:  # noqa: BLE001
                print(f"crowd task index publish skipped: {exc}", file=sys.stderr)
        body = comment_for_plan(plan)
        issue_number = (event.get("issue") or {}).get("number")
        if body and issue_number:
            post_comment(repo, token, int(issue_number), body)
    except Exception as exc:  # noqa: BLE001
        print(f"crowd workflow failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"action": plan.get("action")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
