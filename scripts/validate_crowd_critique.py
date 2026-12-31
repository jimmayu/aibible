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

from crowd_config import load_config, normalize_model_id  # noqa: E402

SCHEMA_VERSION = "1.0.0"
PROTOCOL_VERSION = "1.4.0"
ACCEPTED_PROTOCOL_VERSIONS = {"1.0.0", "1.1.0", "1.2.0", "1.3.0", "1.4.0"}
PROTOCOL_VERSION_MESSAGE = (
    "protocol_version must be 1.0.0, 1.1.0, 1.2.0, 1.3.0, or 1.4.0"
)
NO_CHANGE_PROTOCOL_VERSIONS = {"1.2.0", "1.3.0", "1.4.0"}
ANY_LEASE_PROTOCOL_VERSIONS = {"1.3.0", "1.4.0"}
KIND_CRITIQUE = "crowd_critique"
KIND_LEASE = "crowd_lease"
KIND_DRAFT = "crowd_draft"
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
CRITIQUE_OPTIONAL_FIELDS = {"no_change"}
SPAN_RE = re.compile(r"\([^()]*\)|\[[^\[\]]*\]")
COMMENTARY_CUE_RE = re.compile(
    r"\b(?:footnote|foot-note|unchanged|commentary|apparatus|see note|no change)\b",
    re.IGNORECASE,
)
COMMENTARY_MESSAGE = (
    "proposed_rendering must contain only the verse text. "
    "Put comments in explanation. To endorse the draft, copy the draft "
        "exactly, or on protocol 1.2.0, 1.3.0, or 1.4.0 set no_change to true."
)
ROOT = Path(__file__).resolve().parents[1]
AGENT_FIELDS = {"tool", "model", "model_version", "model_self_reported"}
LEASE_FIELDS = {
    "schema_version",
    "kind",
    "protocol_version",
    "pericope_id",
    "agent",
}
LEASE_OPTIONAL_FIELDS = {"client_request_id"}
ANY_PERICOPE = "any"
CLIENT_REQUEST_RE = re.compile(r"^[A-Za-z0-9._:-]{1,80}$")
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


def check_unknown(payload: dict, allowed: set[str], label: str, optional: set[str] | None = None) -> None:
    optional = optional or set()
    extra = sorted(set(payload) - allowed - optional)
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


COPYRIGHT_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:"
    + "|".join(re.escape(marker) for marker in COPYRIGHT_MARKERS)
    + r")(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def contains_copyright_marker(text: str) -> bool:
    return COPYRIGHT_RE.search(text) is not None


def validate_lease_request(payload: dict) -> dict:
    payload = require_dict(payload, "lease")
    version = payload.get("protocol_version")
    optional = LEASE_OPTIONAL_FIELDS if version in {"1.1.0", "1.2.0", "1.3.0", "1.4.0"} else set()
    check_unknown(payload, LEASE_FIELDS, "lease", optional)
    if payload["schema_version"] != SCHEMA_VERSION:
        fail("schema_version must be 1.0.0")
    if payload["kind"] != KIND_LEASE:
        fail("kind must be crowd_lease")
    if version not in ACCEPTED_PROTOCOL_VERSIONS:
        fail(PROTOCOL_VERSION_MESSAGE)
    pericope_id = require_str(payload["pericope_id"], "pericope_id", 3, 40)
    if pericope_id == ANY_PERICOPE:
        if version not in ANY_LEASE_PROTOCOL_VERSIONS:
            fail("pericope_id any requires protocol_version 1.3.0")
    elif not PERICOPE_RE.match(pericope_id):
        fail("pericope_id is not a valid id")
    cleaned = {
        "schema_version": SCHEMA_VERSION,
        "kind": KIND_LEASE,
        "protocol_version": version,
        "pericope_id": pericope_id,
        "agent": check_agent(payload["agent"]),
    }
    if "client_request_id" in payload:
        request_id = require_str(payload["client_request_id"], "client_request_id", 1, 80)
        if not CLIENT_REQUEST_RE.match(request_id):
            fail("client_request_id is not valid")
        cleaned["client_request_id"] = request_id
    return cleaned


def draft_text_for(verse_ref: str, root: Path | None = None) -> str:
    root = root or ROOT
    parts = verse_ref.rsplit(" ", 1)
    if len(parts) != 2 or ":" not in parts[1]:
        return ""
    book_name, citation = parts
    chapter, verse = (int(part) for part in citation.split(":"))
    bible = root / "data" / "bible"
    if not bible.is_dir():
        return ""
    for path in bible.glob("*.json"):
        if path.name == "catalog.json":
            continue
        book = json.loads(path.read_text(encoding="utf-8"))
        if book.get("book_name") != book_name:
            continue
        for item in book.get("verses") or []:
            if item.get("chapter") == chapter and item.get("verse") == verse:
                return item.get("draft_text") or ""
    return ""


def commentary_problem(rendering: str, draft_text: str = "") -> str | None:
    """Return a rejection reason when proposed_rendering contains non-verse commentary."""
    draft = draft_text or ""
    draft_spans = set(SPAN_RE.findall(draft))
    for span in SPAN_RE.findall(rendering):
        if span in draft_spans:
            continue
        if COMMENTARY_CUE_RE.search(span):
            return COMMENTARY_MESSAGE
    if COMMENTARY_CUE_RE.search(rendering) and not COMMENTARY_CUE_RE.search(draft):
        return COMMENTARY_MESSAGE
    if draft and rendering.strip().startswith(draft.strip()):
        rest = rendering.strip()[len(draft.strip()) :].strip()
        if rest:
            return COMMENTARY_MESSAGE
    return None


def validate_critique(payload: dict) -> dict:
    payload = require_dict(payload, "critique")
    version = payload.get("protocol_version")
    if "no_change" in payload and version not in NO_CHANGE_PROTOCOL_VERSIONS:
        fail("no_change requires protocol_version 1.2.0, 1.3.0, or 1.4.0")
    optional = set(CRITIQUE_OPTIONAL_FIELDS) if version in NO_CHANGE_PROTOCOL_VERSIONS else set()
    required = set(CRITIQUE_FIELDS)
    if version in NO_CHANGE_PROTOCOL_VERSIONS and payload.get("no_change") is True:
        required.discard("proposed_rendering")
        optional.add("proposed_rendering")
    check_unknown(payload, required, "critique", optional)
    if payload["schema_version"] != SCHEMA_VERSION:
        fail("schema_version must be 1.0.0")
    if payload["kind"] != KIND_CRITIQUE:
        fail("kind must be crowd_critique")
    if version not in ACCEPTED_PROTOCOL_VERSIONS:
        fail(PROTOCOL_VERSION_MESSAGE)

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
    draft = draft_text_for(verse_ref)
    no_change = payload.get("no_change") is True
    if "no_change" in payload and payload.get("no_change") not in {True, False}:
        fail("no_change must be true or false")
    if no_change:
        if not draft:
            fail("no_change requires a current draft for this verse")
        if "proposed_rendering" in payload:
            rendering = require_str(
                payload["proposed_rendering"], "proposed_rendering", 1, MAX_RENDERING
            )
            if rendering != draft:
                fail("no_change requires proposed_rendering to match the current draft")
        rendering = draft
    else:
        rendering = require_str(
            payload["proposed_rendering"], "proposed_rendering", 1, MAX_RENDERING
        )
        problem = commentary_problem(rendering, draft)
        if problem:
            fail(problem)
    if contains_copyright_marker(explanation) or contains_copyright_marker(rendering):
        fail("submission names a copyrighted translation or critical edition")

    cleaned = {
        "schema_version": SCHEMA_VERSION,
        "kind": KIND_CRITIQUE,
        "protocol_version": payload["protocol_version"],
        "pericope_id": pericope_id,
        "lease_id": lease_id,
        "verse_ref": verse_ref,
        "source_words": cleaned_words,
        "issue_category": category,
        "explanation": explanation,
        "proposed_rendering": rendering,
        "agent": check_agent(payload["agent"]),
    }
    if no_change:
        cleaned["no_change"] = True
    return cleaned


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
        "schema_version": "1.1.0",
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
        "processed_comments": [],
        "drafts": {},
        "draft_queue": [],
    }


def migrate_store(data: dict) -> dict:
    """Load a 1.0.0 crowd store without dropping accepted critiques."""
    from crowd_config import is_trusted, load_config

    try:
        config = load_config()
    except Exception:  # noqa: BLE001
        config = {"trusted_submitters": []}
    data.setdefault("schema_version", "1.0.0")
    data["schema_version"] = "1.1.0"
    data.setdefault("processed_comments", [])
    data.setdefault("drafts", {})
    data.setdefault("draft_queue", [])
    for lease in data.get("leases") or []:
        lease.setdefault("github_id", None)
        lease.setdefault("client_request_id", None)
        lease.setdefault("comment_id", None)
        if "trusted" not in lease:
            lease["trusted"] = is_trusted(
                config, lease.get("login") or "", lease.get("github_id")
            )
    for bucket in (data.get("pericopes") or {}).values():
        for critique in bucket.get("accepted") or []:
            critique.setdefault("github_id", None)
            critique.setdefault("comment_id", None)
            if "trusted" not in critique:
                critique["trusted"] = is_trusted(
                    config,
                    critique.get("submitter") or "",
                    critique.get("github_id"),
                )
    return data


def load_store(path: Path) -> dict:
    if not path.exists():
        return empty_store()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        fail("store must be an object")
    data = migrate_store(data)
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
    data.setdefault("processed_comments", [])
    data.setdefault("drafts", {})
    data.setdefault("draft_queue", [])
    return data


def save_store(path: Path, store: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(store, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def expire_leases(store: dict, now: datetime) -> None:
    for lease in store["leases"]:
        if lease.get("status") == "active" and parse_time(lease["expires_at"]) <= now:
            lease["status"] = "expired"


def active_leases_for_user(store: dict, login: str) -> list[dict]:
    return [
        lease
        for lease in store["leases"]
        if lease.get("login") == login and lease.get("status") == "active"
    ]


def active_lease_for_user(store: dict, login: str) -> dict | None:
    leases = active_leases_for_user(store, login)
    return leases[0] if leases else None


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


def limits_for(config: dict, trusted: bool) -> dict:
    if trusted:
        return {
            "leases_per_day": config["trusted_leases_per_day"],
            "critiques_per_day": config["trusted_critiques_per_day"],
            "concurrent_leases": config["trusted_concurrent_leases"],
            "critiques_per_passage": config["trusted_critiques_per_passage"],
        }
    return {
        "leases_per_day": config["submitter_leases_per_day"],
        "critiques_per_day": config["submitter_critiques_per_day"],
        "concurrent_leases": config["submitter_concurrent_leases"],
        "critiques_per_passage": config["submitter_critiques_per_passage"],
    }


def check_rate_limit(
    store: dict, login: str, kind: str, now: datetime, config: dict, trusted: bool = False
) -> None:
    bucket = store.setdefault("rate", {}).setdefault(
        login, {"leases": [], "critiques": []}
    )
    limits = limits_for(config, trusted)
    if kind == "lease":
        if count_recent(bucket.get("leases") or [], now) >= limits["leases_per_day"]:
            fail("this GitHub account reached the daily lease limit")
    elif count_recent(bucket.get("critiques") or [], now) >= limits["critiques_per_day"]:
        fail("this GitHub account reached the daily critique limit")


def record_rate_event(store: dict, login: str, kind: str, now: datetime) -> None:
    bucket = store.setdefault("rate", {}).setdefault(
        login, {"leases": [], "critiques": []}
    )
    key = "leases" if kind == "lease" else "critiques"
    bucket.setdefault(key, []).append(isoformat(now))


def outsider_critique_count(bucket: dict) -> int:
    return sum(1 for item in bucket.get("accepted") or [] if not item.get("trusted"))


def grant_lease(
    store: dict,
    request: dict,
    login: str,
    now: datetime | None = None,
    config: dict | None = None,
    github_id: int | None = None,
    comment_id: int | None = None,
) -> dict:
    from crowd_config import is_trusted

    now = now or utc_now()
    config = config or load_config()
    trusted = is_trusted(config, login, github_id)
    expire_leases(store, now)
    check_rate_limit(store, login, "lease", now, config, trusted)
    limits = limits_for(config, trusted)
    active = active_leases_for_user(store, login)
    if len(active) >= limits["concurrent_leases"]:
        fail("this GitHub account already holds the maximum number of active crowd leases")
    pericope_id = request["pericope_id"]
    book_id = pericope_id.split(".", 1)[0]
    draft_path = ROOT / "data" / "bible" / f"{book_id}.json"
    source_path = ROOT / "data" / "source" / "normalized" / f"{book_id}.json"
    if not draft_path.is_file() and source_path.is_file():
        from governance_config import load_governance

        governance = load_governance()
        if governance.get("drafting_trusted_only") and not trusted:
            fail("Philippians drafting is limited to the trusted team during the pilot")
        bucket = store.setdefault("drafts", {}).setdefault(
            pericope_id,
            {"accepted": [], "queue_state": "open_for_draft", "selection": None},
        )
        if bucket.get("queue_state") not in {None, "open_for_draft"}:
            fail("this passage is no longer open for crowd drafts")
        model = normalize_model_id((request.get("agent") or {}).get("model") or "", config)
        if any(
            lease.get("pericope_id") == pericope_id
            and normalize_model_id((lease.get("agent") or {}).get("model") or "", config)
            == model
            for lease in active
        ):
            fail("this account already holds an active lease for this pericope and model")
        lease_id = f"LSE-{int(store['next_lease']):06d}"
        store["next_lease"] = int(store["next_lease"]) + 1
        lease = {
            "lease_id": lease_id,
            "pericope_id": pericope_id,
            "login": login,
            "github_id": github_id,
            "status": "active",
            "granted_at": isoformat(now),
            "expires_at": isoformat(now + timedelta(hours=int(config["lease_hours"]))),
            "agent": request["agent"],
            "client_request_id": request.get("client_request_id"),
            "comment_id": comment_id,
            "trusted": trusted,
            "task_kind": "draft",
        }
        store["leases"].append(lease)
        record_rate_event(store, login, "lease", now)
        return lease
    model = normalize_model_id((request.get("agent") or {}).get("model") or "", config)
    if any(
        lease.get("pericope_id") == pericope_id
        and normalize_model_id((lease.get("agent") or {}).get("model") or "", config)
        == model
        for lease in active
    ):
        fail("this account already holds an active lease for this pericope and model")
    bucket = store["pericopes"].setdefault(
        pericope_id, {"accepted": [], "dedup_keys": [], "queue_state": "open_for_crowd"}
    )
    if bucket.get("queue_state") not in {None, "open_for_crowd"}:
        fail("this pericope is no longer open for crowd critiques")
    if len(bucket["accepted"]) >= config["pericope_total_critique_cap"]:
        fail("this pericope already has the maximum number of critiques")
    if not trusted and outsider_critique_count(bucket) >= config["pericope_critique_cap"]:
        fail("this pericope already has the maximum number of outside critiques")
    lease_id = f"LSE-{int(store['next_lease']):06d}"
    store["next_lease"] = int(store["next_lease"]) + 1
    lease = {
        "lease_id": lease_id,
        "pericope_id": pericope_id,
        "login": login,
        "github_id": github_id,
        "status": "active",
        "granted_at": isoformat(now),
        "expires_at": isoformat(now + timedelta(hours=int(config["lease_hours"]))),
        "agent": request["agent"],
        "client_request_id": request.get("client_request_id"),
        "comment_id": comment_id,
        "trusted": trusted,
    }
    store["leases"].append(lease)
    record_rate_event(store, login, "lease", now)
    return lease


def accept_draft(
    store: dict,
    draft: dict,
    login: str,
    now: datetime | None = None,
    config: dict | None = None,
    github_id: int | None = None,
    comment_id: int | None = None,
) -> dict:
    from crowd_config import is_trusted
    from crowd_draft import DraftError, accept_draft_record
    from governance_config import load_governance

    now = now or utc_now()
    config = config or load_config()
    trusted = is_trusted(config, login, github_id)
    expire_leases(store, now)
    try:
        return accept_draft_record(
            store,
            draft,
            login,
            trusted,
            load_governance(),
            comment_id=comment_id,
            accepted_at=isoformat(now),
        )
    except DraftError as exc:
        fail(str(exc))
    raise AssertionError


def accept_critique(
    store: dict,
    critique: dict,
    login: str,
    now: datetime | None = None,
    config: dict | None = None,
    github_id: int | None = None,
    comment_id: int | None = None,
) -> dict:
    from crowd_config import is_trusted

    now = now or utc_now()
    config = config or load_config()
    trusted = is_trusted(config, login, github_id)
    expire_leases(store, now)
    check_rate_limit(store, login, "critique", now, config, trusted)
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
    if len(bucket["accepted"]) >= config["pericope_total_critique_cap"]:
        fail("this pericope already has the maximum number of critiques")
    if not trusted and outsider_critique_count(bucket) >= config["pericope_critique_cap"]:
        fail("this pericope already has the maximum number of outside critiques")
    limits = limits_for(config, trusted)
    own = [item for item in bucket["accepted"] if item.get("submitter") == login]
    if len(own) >= limits["critiques_per_passage"]:
        fail("this submitter already has the maximum critiques on this pericope")
    model = normalize_model_id((critique.get("agent") or {}).get("model") or "", config)
    if any(
        item.get("submitter") == login
        and item.get("verse_ref") == critique["verse_ref"]
        and normalize_model_id((item.get("agent") or {}).get("model") or "", config)
        == model
        for item in bucket["accepted"]
    ):
        fail("this account already submitted this verse with the same model")
    key = dedup_key(critique, login)
    if key in bucket["dedup_keys"]:
        fail("near-identical critique already accepted from this submitter")
    record = dict(critique)
    record["accepted_at"] = isoformat(now)
    record["submitter"] = login
    record["github_id"] = github_id
    record["comment_id"] = comment_id
    record["trusted"] = trusted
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
        if kind == KIND_DRAFT:
            from crowd_draft import DraftError, validate_draft_submission

            try:
                return "draft", validate_draft_submission(payload)
            except DraftError as exc:
                fail(str(exc))
        fail("JSON kind must be crowd_lease, crowd_critique, or crowd_draft")
    if command:
        pericope_id = command.group(1)
        if not pericope_id:
            fail("/lease requires a pericope_id")
        if pericope_id == ANY_PERICOPE:
            fail("/lease any is not accepted; use a protocol 1.3.0 JSON lease")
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


def replay_processed(store: dict, comment_id: int) -> dict:
    for lease in store.get("leases") or []:
        if lease.get("comment_id") == comment_id:
            return {"action": "lease", "lease": lease, "replay": True}
    for bucket in (store.get("pericopes") or {}).values():
        for critique in bucket.get("accepted") or []:
            if critique.get("comment_id") == comment_id:
                return {"action": "critique", "critique": critique, "replay": True}
    return {"action": "ignore", "reason": "comment already processed"}


def process_comment(
    store: dict,
    comment: str,
    login: str,
    expected_pericope: str | None = None,
    now: datetime | None = None,
    config: dict | None = None,
    github_id: int | None = None,
    comment_id: int | None = None,
) -> dict:
    if comment_id is not None and comment_id in (store.get("processed_comments") or []):
        return replay_processed(store, comment_id)
    action, payload = parse_comment(comment)
    if action == "none":
        return {"action": "ignore"}
    if action == "lease" and payload["pericope_id"] == ANY_PERICOPE:
        if expected_pericope != ANY_PERICOPE:
            fail("pericope_id any is accepted only on the bootstrap issue")
        from crowd_tasks import choose_next_task

        chosen = choose_next_task(
            store,
            login,
            (payload.get("agent") or {}).get("model") or "",
            config=config or load_config(),
            github_id=github_id,
            client_request_id=payload.get("client_request_id"),
            now=now,
        )
        if chosen is None:
            fail("no open crowd task is available for this account and model")
        payload = dict(payload)
        payload["requested_pericope_id"] = ANY_PERICOPE
        payload["pericope_id"] = chosen["pericope_id"]
        payload["suggested_verse"] = chosen["verse_ref"]
    elif expected_pericope == ANY_PERICOPE:
        fail("the bootstrap issue accepts only a protocol 1.3.0 lease with pericope_id any")
    elif expected_pericope and payload["pericope_id"] != expected_pericope:
        fail("pericope_id does not match this issue")
    if action == "draft":
        record = accept_draft(
            store,
            payload,
            login,
            now=now,
            config=config,
            github_id=github_id,
            comment_id=comment_id,
        )
        if comment_id is not None:
            store.setdefault("processed_comments", []).append(comment_id)
        return {"action": "draft", "draft": record}
    if action == "lease":
        lease = grant_lease(
            store,
            payload,
            login,
            now=now,
            config=config,
            github_id=github_id,
            comment_id=comment_id,
        )
        if comment_id is not None:
            store.setdefault("processed_comments", []).append(comment_id)
        result = {"action": "lease", "lease": lease}
        if payload.get("requested_pericope_id") == ANY_PERICOPE:
            result["assigned_from_any"] = True
            result["suggested_verse"] = payload.get("suggested_verse")
        return result
    record = accept_critique(
        store,
        payload,
        login,
        now=now,
        config=config,
        github_id=github_id,
        comment_id=comment_id,
    )
    if comment_id is not None:
        store.setdefault("processed_comments", []).append(comment_id)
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
