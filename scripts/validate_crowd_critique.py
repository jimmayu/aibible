#!/usr/bin/env python3
"""Validate MABT crowd-critique submissions.

This module treats every submission as untrusted data. It parses JSON,
checks a fixed schema, and never executes submission content. The standard
library is enough; CI does not install a JSON Schema package.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from crowd_config import load_config  # noqa: E402

SCHEMA_VERSION = "1.0.0"
PROTOCOL_VERSION = "1.0.0"
KIND_CRITIQUE = "crowd_critique"
KIND_LEASE = "crowd_lease"
LEASE_HOURS = 24
PERICOPE_CAP = 8
MAX_COMMENT_CHARS = 8000
MAX_EXPLANATION = 1200
MAX_RENDERING = 500

PERICOPE_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.p[0-9]{2}$")
LEASE_RE = re.compile(r"^LSE-[0-9]{6}$")
VERSE_REF_RE = re.compile(
    r"^[1-3]? ?[A-Z][A-Za-z]+(?: [A-Za-z]+)? [0-9]+:[0-9]+$"
)
SOURCE_WORD_RE = re.compile(
    r"^[\u0370-\u03FF\u1F00-\u1FFF\u0590-\u05FF\uFB1D-\uFB4F"
    r"\u0300-\u036F\u1DC0-\u1DFF'’\-]+$"
)
ISSUE_CATEGORIES = {
    "fidelity",
    "italics",
    "glossary",
    "footnote",
    "theology",
    "style",
    "copyright",
    "other",
}
CRITIQUE_FIELDS = {
    "schema_version",
    "kind",
    "protocol_version",
    "pericope_id",
    "lease_id",
    "verse_ref",
    "source_words",
    "issue_category",
    "explanation",
    "proposed_rendering",
    "agent",
}
AGENT_FIELDS = {"tool", "model", "model_version", "model_self_reported"}
LEASE_FIELDS = {
    "schema_version",
    "kind",
    "protocol_version",
    "pericope_id",
    "agent",
}
COPYRIGHT_MARKERS = (
    "esv",
    "niv",
    "nasb",
    "csb",
    "nlt",
    "net bible",
    "nrsv",
    "na28",
    "ubs5",
    "ubs4",
    "bhs",
    "bhq",
)
FENCE_RE = re.compile(
    r"```(?:json)?\s*(\{.*?\})\s*```",
    re.DOTALL | re.IGNORECASE,
)
LEASE_COMMAND_RE = re.compile(
    r"(?im)^\s*/lease(?:\s+([a-z0-9]+(?:-[a-z0-9]+)*\.p[0-9]{2}))?\s*$"
)


class ValidationError(Exception):
    """A submission failed closed."""


def fail(message: str) -> None:
    raise ValidationError(message)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def isoformat(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


def extract_json_objects(comment: str) -> list[dict]:
    if not isinstance(comment, str):
        fail("comment must be text")
    if len(comment) > MAX_COMMENT_CHARS:
        fail("comment exceeds the size limit")
    objects = []
    for match in FENCE_RE.finditer(comment):
        raw = match.group(1)
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            fail(f"fenced JSON is invalid ({exc})")
        if not isinstance(payload, dict):
            fail("fenced JSON must be an object")
        objects.append(payload)
    return objects


def require_dict(value, label: str) -> dict:
    if not isinstance(value, dict):
        fail(f"{label} must be an object")
    return value


def require_str(value, label: str, min_len: int, max_len: int) -> str:
    if not isinstance(value, str):
        fail(f"{label} must be a string")
    text = value.strip()
    if len(text) < min_len or len(text) > max_len:
        fail(f"{label} length must be {min_len} to {max_len}")
    if "\x00" in text:
        fail(f"{label} contains a NUL byte")
    return text


def check_unknown(payload: dict, allowed: set[str], label: str) -> None:
    extra = sorted(set(payload) - allowed)
    if extra:
        fail(f"{label} has unknown fields: {', '.join(extra)}")
    missing = sorted(allowed - set(payload))
    if missing:
        fail(f"{label} is missing fields: {', '.join(missing)}")


def check_agent(agent) -> dict:
    agent = require_dict(agent, "agent")
    check_unknown(agent, AGENT_FIELDS, "agent")
    cleaned = {
        "tool": require_str(agent["tool"], "agent.tool", 1, 80),
        "model": require_str(agent["model"], "agent.model", 1, 80),
        "model_version": require_str(
            agent["model_version"], "agent.model_version", 1, 80
        ),
        "model_self_reported": agent["model_self_reported"],
    }
    if cleaned["model_self_reported"] is not True:
        fail("agent.model_self_reported must be true")
    return cleaned


def contains_copyright_marker(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in COPYRIGHT_MARKERS)


def validate_lease_request(payload: dict) -> dict:
    payload = require_dict(payload, "lease")
    check_unknown(payload, LEASE_FIELDS, "lease")
    if payload["schema_version"] != SCHEMA_VERSION:
        fail("schema_version must be 1.0.0")
    if payload["kind"] != KIND_LEASE:
        fail("kind must be crowd_lease")
    if payload["protocol_version"] != PROTOCOL_VERSION:
        fail("protocol_version must be 1.0.0")
    pericope_id = require_str(payload["pericope_id"], "pericope_id", 5, 40)
    if not PERICOPE_RE.match(pericope_id):
        fail("pericope_id is not a valid id")
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": KIND_LEASE,
        "protocol_version": PROTOCOL_VERSION,
        "pericope_id": pericope_id,
        "agent": check_agent(payload["agent"]),
    }


def validate_critique(payload: dict) -> dict:
    payload = require_dict(payload, "critique")
    check_unknown(payload, CRITIQUE_FIELDS, "critique")
    if payload["schema_version"] != SCHEMA_VERSION:
        fail("schema_version must be 1.0.0")
    if payload["kind"] != KIND_CRITIQUE:
        fail("kind must be crowd_critique")
    if payload["protocol_version"] != PROTOCOL_VERSION:
        fail("protocol_version must be 1.0.0")

    pericope_id = require_str(payload["pericope_id"], "pericope_id", 5, 40)
    if not PERICOPE_RE.match(pericope_id):
        fail("pericope_id is not a valid id")
    lease_id = require_str(payload["lease_id"], "lease_id", 10, 10)
    if not LEASE_RE.match(lease_id):
        fail("lease_id is not a valid id")
    verse_ref = require_str(payload["verse_ref"], "verse_ref", 5, 40)
    if not VERSE_REF_RE.match(verse_ref):
        fail("verse_ref is not a valid citation")

    words = payload["source_words"]
    if not isinstance(words, list) or not (1 <= len(words) <= 8):
        fail("source_words must be an array of 1 to 8 items")
    cleaned_words = []
    for index, word in enumerate(words):
        token = require_str(word, f"source_words[{index}]", 1, 40)
        if not SOURCE_WORD_RE.match(token):
            fail(f"source_words[{index}] must cite Greek or Hebrew letters")
        cleaned_words.append(token)

    category = payload["issue_category"]
    if category not in ISSUE_CATEGORIES:
        fail("issue_category is not allowed")
    explanation = require_str(
        payload["explanation"], "explanation", 20, MAX_EXPLANATION
    )
    rendering = require_str(
        payload["proposed_rendering"], "proposed_rendering", 1, MAX_RENDERING
    )
    if contains_copyright_marker(explanation) or contains_copyright_marker(rendering):
        fail("submission names a copyrighted translation or critical edition")

    return {
        "schema_version": SCHEMA_VERSION,
        "kind": KIND_CRITIQUE,
        "protocol_version": PROTOCOL_VERSION,
        "pericope_id": pericope_id,
        "lease_id": lease_id,
        "verse_ref": verse_ref,
        "source_words": cleaned_words,
        "issue_category": category,
        "explanation": explanation,
        "proposed_rendering": rendering,
        "agent": check_agent(payload["agent"]),
    }


def dedup_key(critique: dict, submitter: str = "") -> str:
    material = {
        "pericope_id": critique["pericope_id"],
        "verse_ref": critique["verse_ref"].lower(),
        "source_words": [word.lower() for word in critique["source_words"]],
        "issue_category": critique["issue_category"],
        "proposed_rendering": " ".join(critique["proposed_rendering"].lower().split()),
        "submitter": submitter,
    }
    blob = json.dumps(material, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def empty_store() -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "next_lease": 1,
        "leases": [],
        "pericopes": {},
        "reputation": {},
        "rate": {},
        "consensus": {},
        "open_pericopes": [],
        "revision_queue": [],
        "human_queue": [],
        "spot_check_queue": [],
        "ready_count": 0,
    }


def load_store(path: Path) -> dict:
    if not path.exists():
        return empty_store()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        fail("store must be an object")
    data.setdefault("schema_version", SCHEMA_VERSION)
    data.setdefault("next_lease", 1)
    data.setdefault("leases", [])
    data.setdefault("pericopes", {})
    data.setdefault("reputation", {})
    data.setdefault("rate", {})
    data.setdefault("consensus", {})
    data.setdefault("open_pericopes", [])
    data.setdefault("revision_queue", [])
    data.setdefault("human_queue", [])
    data.setdefault("spot_check_queue", [])
    data.setdefault("ready_count", 0)
    return data


def save_store(path: Path, store: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(store, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def expire_leases(store: dict, now: datetime) -> None:
    for lease in store["leases"]:
        if lease.get("status") == "active" and parse_time(lease["expires_at"]) <= now:
            lease["status"] = "expired"


def active_lease_for_user(store: dict, login: str) -> dict | None:
    for lease in store["leases"]:
        if lease.get("login") == login and lease.get("status") == "active":
            return lease
    return None


def find_lease(store: dict, lease_id: str) -> dict | None:
    for lease in store["leases"]:
        if lease.get("lease_id") == lease_id:
            return lease
    return None


def day_window(now: datetime) -> datetime:
    return now - timedelta(hours=24)


def count_recent(events: list[str], now: datetime) -> int:
    cutoff = day_window(now)
    return sum(1 for stamp in events if parse_time(stamp) > cutoff)


def check_rate_limit(store: dict, login: str, kind: str, now: datetime, config: dict) -> None:
    bucket = store.setdefault("rate", {}).setdefault(
        login, {"leases": [], "critiques": []}
    )
    if kind == "lease":
        if count_recent(bucket.get("leases") or [], now) >= config["submitter_leases_per_day"]:
            fail("this GitHub account reached the daily lease limit")
    elif count_recent(bucket.get("critiques") or [], now) >= config[
        "submitter_critiques_per_day"
    ]:
        fail("this GitHub account reached the daily critique limit")


def record_rate_event(store: dict, login: str, kind: str, now: datetime) -> None:
    bucket = store.setdefault("rate", {}).setdefault(
        login, {"leases": [], "critiques": []}
    )
    key = "leases" if kind == "lease" else "critiques"
    bucket.setdefault(key, []).append(isoformat(now))


def grant_lease(
    store: dict,
    request: dict,
    login: str,
    now: datetime | None = None,
    config: dict | None = None,
) -> dict:
    now = now or utc_now()
    config = config or load_config()
    expire_leases(store, now)
    check_rate_limit(store, login, "lease", now, config)
    if active_lease_for_user(store, login):
        fail("this GitHub account already holds an active crowd lease")
    pericope_id = request["pericope_id"]
    bucket = store["pericopes"].setdefault(
        pericope_id, {"accepted": [], "dedup_keys": [], "queue_state": "open_for_crowd"}
    )
    if bucket.get("queue_state") not in {None, "open_for_crowd"}:
        fail("this pericope is no longer open for crowd critiques")
    if len(bucket["accepted"]) >= config["pericope_critique_cap"]:
        fail("this pericope already has the maximum number of critiques")
    lease_id = f"LSE-{int(store['next_lease']):06d}"
    store["next_lease"] = int(store["next_lease"]) + 1
    lease = {
        "lease_id": lease_id,
        "pericope_id": pericope_id,
        "login": login,
        "status": "active",
        "granted_at": isoformat(now),
        "expires_at": isoformat(now + timedelta(hours=int(config["lease_hours"]))),
        "agent": request["agent"],
    }
    store["leases"].append(lease)
    record_rate_event(store, login, "lease", now)
    return lease


def accept_critique(
    store: dict,
    critique: dict,
    login: str,
    now: datetime | None = None,
    config: dict | None = None,
) -> dict:
    now = now or utc_now()
    config = config or load_config()
    expire_leases(store, now)
    check_rate_limit(store, login, "critique", now, config)
    lease = find_lease(store, critique["lease_id"])
    if lease is None:
        fail("lease_id is unknown")
    if lease["login"] != login:
        fail("lease_id belongs to a different GitHub account")
    if lease["status"] != "active":
        fail("lease is not active")
    if lease["pericope_id"] != critique["pericope_id"]:
        fail("pericope_id does not match the lease")
    bucket = store["pericopes"].setdefault(
        critique["pericope_id"],
        {"accepted": [], "dedup_keys": [], "queue_state": "open_for_crowd"},
    )
    if bucket.get("queue_state") not in {None, "open_for_crowd"}:
        fail("this pericope is no longer open for crowd critiques")
    if len(bucket["accepted"]) >= config["pericope_critique_cap"]:
        fail("this pericope already has the maximum number of critiques")
    key = dedup_key(critique, login)
    if key in bucket["dedup_keys"]:
        fail("near-identical critique already accepted from this submitter")
    if any(item.get("submitter") == login for item in bucket["accepted"]):
        fail("this submitter already has an accepted critique on this pericope")
    record = dict(critique)
    record["accepted_at"] = isoformat(now)
    record["submitter"] = login
    record["dedup_key"] = key
    record["model_self_reported"] = True
    bucket["accepted"].append(record)
    bucket["dedup_keys"].append(key)
    lease["status"] = "fulfilled"
    lease["fulfilled_at"] = isoformat(now)
    record_rate_event(store, login, "critique", now)
    return record


def parse_comment(comment: str) -> tuple[str, dict | None]:
    """Return ('lease'|'critique'|'none', payload)."""
    objects = extract_json_objects(comment)
    command = LEASE_COMMAND_RE.search(comment)
    if len(objects) > 1:
        fail("comment must contain at most one fenced JSON object")
    if objects:
        payload = objects[0]
        kind = payload.get("kind")
        if kind == KIND_LEASE:
            return "lease", validate_lease_request(payload)
        if kind == KIND_CRITIQUE:
            return "critique", validate_critique(payload)
        fail("JSON kind must be crowd_lease or crowd_critique")
    if command:
        pericope_id = command.group(1)
        if not pericope_id:
            fail("/lease requires a pericope_id")
        return "lease", {
            "schema_version": SCHEMA_VERSION,
            "kind": KIND_LEASE,
            "protocol_version": PROTOCOL_VERSION,
            "pericope_id": pericope_id,
            "agent": {
                "tool": "unspecified",
                "model": "unspecified",
                "model_version": "unspecified",
                "model_self_reported": True,
            },
        }
    return "none", None


def process_comment(
    store: dict,
    comment: str,
    login: str,
    expected_pericope: str | None = None,
    now: datetime | None = None,
    config: dict | None = None,
) -> dict:
    action, payload = parse_comment(comment)
    if action == "none":
        return {"action": "ignore"}
    if expected_pericope and payload["pericope_id"] != expected_pericope:
        fail("pericope_id does not match this issue")
    if action == "lease":
        lease = grant_lease(store, payload, login, now=now, config=config)
        return {"action": "lease", "lease": lease}
    record = accept_critique(store, payload, login, now=now, config=config)
    return {"action": "critique", "critique": record}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="JSON submission or comment fixture")
    parser.add_argument(
        "--comment",
        action="store_true",
        help="Treat the file as an issue comment rather than raw JSON",
    )
    args = parser.parse_args(argv)
    text = args.path.read_text(encoding="utf-8")
    try:
        if args.comment:
            action, payload = parse_comment(text)
            if action == "none":
                fail("comment contains no crowd submission")
            print(json.dumps({"ok": True, "action": action, "payload": payload}, indent=2))
        else:
            payload = json.loads(text)
            kind = payload.get("kind")
            if kind == KIND_LEASE:
                cleaned = validate_lease_request(payload)
            else:
                cleaned = validate_critique(payload)
            print(json.dumps({"ok": True, "payload": cleaned}, indent=2))
    except (ValidationError, json.JSONDecodeError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
