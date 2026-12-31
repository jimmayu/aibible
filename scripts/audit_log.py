#!/usr/bin/env python3
"""Append-only SHA-256 audit chain for crowd drafts and decisions."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT / "data" / "audit" / "log.jsonl"
GENESIS_PREV = "0" * 64
REQUIRED_EVENT_FIELDS = (
    "event_id",
    "kind",
    "recorded_at",
    "account",
    "model",
    "passage",
    "verse_ref",
    "outcome",
    "spec_clause",
    "prev_hash",
    "event_hash",
)


class AuditError(ValueError):
    """The audit chain is incomplete or altered."""


def canonical_event(event: dict) -> str:
    payload = {key: event[key] for key in event if key != "event_hash"}
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def event_hash(event: dict) -> str:
    return hashlib.sha256(canonical_event(event).encode("utf-8")).hexdigest()


def genesis_event() -> dict:
    event = {
        "event_id": "EVT-000000",
        "kind": "genesis",
        "recorded_at": "2026-12-31T00:00:00Z",
        "account": "jimmayu",
        "model": "",
        "passage": "",
        "verse_ref": "",
        "outcome": "published",
        "spec_clause": "docs/GOVERNANCE_DESIGN.md section 5 audit trail",
        "prev_hash": GENESIS_PREV,
        "input_ids": [],
    }
    event["event_hash"] = event_hash(event)
    return event


def load_events(path: Path | None = None) -> list[dict]:
    log_path = path or LOG_PATH
    if not log_path.is_file():
        return []
    events = []
    for line_no, line in enumerate(log_path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise AuditError(f"line {line_no} is not JSON ({exc})") from exc
        if not isinstance(event, dict):
            raise AuditError(f"line {line_no} must be an object")
        events.append(event)
    return events


def verify_events(events: list[dict]) -> dict:
    if not events:
        raise AuditError("audit log is empty")
    seen = set()
    prev = GENESIS_PREV
    for index, event in enumerate(events):
        missing = [field for field in REQUIRED_EVENT_FIELDS if field not in event]
        if missing:
            raise AuditError(f"{event.get('event_id') or index} missing {', '.join(missing)}")
        if not str(event.get("spec_clause") or "").strip():
            raise AuditError(f"{event['event_id']} has no spec clause")
        if event["event_id"] in seen:
            raise AuditError(f"duplicate event {event['event_id']}")
        seen.add(event["event_id"])
        if event["prev_hash"] != prev:
            raise AuditError(f"{event['event_id']} prev_hash does not match the chain")
        expected = event_hash(event)
        if event["event_hash"] != expected:
            raise AuditError(f"{event['event_id']} hash does not match its contents")
        for cited in event.get("cites") or []:
            if cited not in seen and cited != event["event_id"]:
                # cited events must already exist earlier in the chain
                if cited not in {item["event_id"] for item in events[:index]}:
                    raise AuditError(f"{event['event_id']} cites missing event {cited}")
        prev = event["event_hash"]
    if events[0]["kind"] != "genesis":
        raise AuditError("first event must be genesis")
    return {
        "ok": True,
        "events": len(events),
        "head_hash": events[-1]["event_hash"],
        "genesis_hash": events[0]["event_hash"],
    }


def next_event_id(events: list[dict]) -> str:
    return f"EVT-{len(events):06d}"


def append_event(events: list[dict], event: dict) -> dict:
    if not events:
        events.append(genesis_event())
    record = dict(event)
    record["event_id"] = next_event_id(events)
    record["prev_hash"] = events[-1]["event_hash"]
    if not str(record.get("spec_clause") or "").strip():
        raise AuditError("decision has no cited clause")
    record["event_hash"] = event_hash(record)
    events.append(record)
    return record


def write_events(path: Path, events: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(event, ensure_ascii=False, sort_keys=True) for event in events]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def credit_from_events(events: list[dict]) -> dict:
    accounts: dict[str, dict] = {}
    models: dict[str, dict] = {}
    for event in events:
        if event.get("kind") == "genesis":
            continue
        account = event.get("account") or ""
        model = event.get("model") or ""
        if account:
            bucket = accounts.setdefault(
                account,
                {"account": account, "drafts": 0, "critiques": 0, "rejections": 0, "events": 0},
            )
            bucket["events"] += 1
            if event.get("kind") == "draft" and event.get("outcome") == "accepted":
                bucket["drafts"] += 1
            elif event.get("kind") == "critique" and event.get("outcome") == "accepted":
                bucket["critiques"] += 1
            elif event.get("outcome") == "rejected":
                bucket["rejections"] += 1
        if model:
            bucket = models.setdefault(
                model,
                {"model": model, "drafts": 0, "critiques": 0, "rejections": 0, "events": 0},
            )
            bucket["events"] += 1
            if event.get("kind") == "draft" and event.get("outcome") == "accepted":
                bucket["drafts"] += 1
            elif event.get("kind") == "critique" and event.get("outcome") == "accepted":
                bucket["critiques"] += 1
            elif event.get("outcome") == "rejected":
                bucket["rejections"] += 1
    return {
        "notes": "Credit is a public record of logged work. It is not a score and it does not approve text.",
        "accounts": [accounts[key] for key in sorted(accounts)],
        "models": [models[key] for key in sorted(models)],
    }


def history_from_events(events: list[dict]) -> dict:
    verses: dict[str, dict] = {}
    for event in events:
        verse_ref = event.get("verse_ref") or ""
        if not verse_ref:
            continue
        row = verses.setdefault(
            verse_ref,
            {
                "verse_ref": verse_ref,
                "passage": event.get("passage") or "",
                "events": [],
                "selected_text": None,
                "status": "not_approved",
                "notice": "A logged selection is not approved.",
            },
        )
        row["events"].append(
            {
                "event_id": event["event_id"],
                "kind": event["kind"],
                "outcome": event["outcome"],
                "account": event.get("account") or "",
                "model": event.get("model") or "",
                "spec_clause": event.get("spec_clause") or "",
            }
        )
        if event.get("kind") == "selection" and event.get("outcome") == "selected":
            row["selected_text"] = event.get("selected_text")
    return {
        "notice": "A logged selection is not approved. Final approval stays human only.",
        "verses": [verses[key] for key in sorted(verses)],
    }
