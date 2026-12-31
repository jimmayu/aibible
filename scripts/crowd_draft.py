#!/usr/bin/env python3
"""Validate crowd drafts and select agreed candidates.

Checks use repository data and the standard library. They never call a
model, never invent a merge, and never set approved.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from crowd_config import normalize_model_id
from governance_config import load_locked_terms, model_excluded
from validate_crowd_critique import contains_copyright_marker

ROOT = Path(__file__).resolve().parents[1]
ITALIC_RE = re.compile(r"\*([^*]+)\*")
MARKER_RE = re.compile(r"\^([a-z])")
FOOTNOTE_ID_RE = re.compile(r"^[a-z]$")


class DraftError(ValueError):
    """A crowd draft failed a hard check."""


def fail(message: str) -> None:
    raise DraftError(message)


def load_source(book_id: str, root: Path = ROOT) -> dict:
    path = root / "data" / "source" / "normalized" / f"{book_id}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_pericope(pericope_id: str, root: Path = ROOT) -> dict:
    book_id = pericope_id.split(".", 1)[0]
    plan = json.loads((root / "data" / "pericopes" / f"{book_id}.json").read_text(encoding="utf-8"))
    for item in plan.get("pericopes") or []:
        if item.get("pericope_id") == pericope_id:
            copied = dict(item)
            copied["book_id"] = book_id
            copied["book_name"] = plan.get("book_name") or book_id
            return copied
    fail(f"unknown pericope {pericope_id}")
    raise AssertionError


def passage_source_verses(pericope_id: str, root: Path = ROOT) -> list[dict]:
    item = load_pericope(pericope_id, root)
    source = load_source(item["book_id"], root)
    start = tuple(int(part) for part in item["start"].split(":"))
    end = tuple(int(part) for part in item["end"].split(":"))
    rows = []
    for verse in source.get("verses") or []:
        key = (verse["chapter"], verse["verse"])
        if start <= key <= end:
            rows.append(verse)
    return rows


def normalize_draft_text(text: str) -> str:
    return " ".join((text or "").split())


def check_footnotes(verse: dict) -> None:
    text = verse.get("draft_text") or ""
    markers = MARKER_RE.findall(text)
    notes = verse.get("footnotes") or []
    if not isinstance(notes, list):
        fail("footnotes must be an array")
    ids = []
    for note in notes:
        if not isinstance(note, dict):
            fail("each footnote must be an object")
        note_id = note.get("id")
        note_text = note.get("text")
        if not isinstance(note_id, str) or not FOOTNOTE_ID_RE.match(note_id):
            fail("footnote markers must be lowercase letters")
        if not isinstance(note_text, str) or not note_text.strip():
            fail("each footnote marker needs a note")
        ids.append(note_id)
    if sorted(markers) != sorted(ids):
        fail("footnote markers and notes must match")
    if len(ids) != len(set(ids)):
        fail("footnote markers must be unique")


def check_italics(verse: dict) -> None:
    claimed = verse.get("italics") or []
    if not isinstance(claimed, list):
        fail("italics must be an array")
    marked = ITALIC_RE.findall(verse.get("draft_text") or "")
    marked_words = []
    for span in marked:
        marked_words.extend(span.split())
    for word in claimed:
        if not isinstance(word, str) or not word.strip():
            fail("italics entries must be words")
        if word not in marked_words and f"*{word}*" not in (verse.get("draft_text") or ""):
            fail("claimed italics must use the project's italics markers")


def locked_misses(verse: dict, source_verse: dict, locked: dict) -> list[str]:
    text = (verse.get("draft_text") or "").lower()
    strongs = {token.get("strong") for token in source_verse.get("tokens") or []}
    misses = []
    for term in locked.get("terms") or []:
        wanted = set(term.get("strong") or [])
        if not wanted or not (wanted & strongs):
            verse_ref = term.get("verse_ref")
            if verse_ref and verse_ref == source_verse.get("published_ref"):
                rendering = (term.get("rendering") or "").lower()
                if rendering and rendering not in text:
                    misses.append(term["id"])
            continue
        options = [item.lower() for item in (term.get("inflections") or [term.get("rendering")]) if item]
        if options and not any(option in text for option in options):
            misses.append(term["id"])
    return misses


def validate_draft_submission(payload: dict, root: Path = ROOT) -> dict:
    if not isinstance(payload, dict):
        fail("draft must be an object")
    if payload.get("kind") != "crowd_draft":
        fail("kind must be crowd_draft")
    if payload.get("protocol_version") != "1.4.0":
        fail("crowd drafts require protocol_version 1.4.0")
    pericope_id = payload.get("pericope_id")
    if not isinstance(pericope_id, str):
        fail("pericope_id is required")
    source_verses = passage_source_verses(pericope_id, root)
    expected = [verse["published_ref"] for verse in source_verses]
    verses = payload.get("verses")
    if not isinstance(verses, list) or len(verses) != len(expected):
        fail("draft must cover every verse in the leased passage")
    locked = load_locked_terms()
    cleaned_verses = []
    escalations = []
    by_ref = {verse["published_ref"]: verse for verse in source_verses}
    seen = set()
    for index, verse in enumerate(verses):
        if not isinstance(verse, dict):
            fail(f"verses[{index}] must be an object")
        ref = verse.get("verse_ref")
        if ref not in by_ref:
            fail(f"{ref} is outside the leased passage")
        if ref in seen:
            fail(f"duplicate verse {ref}")
        seen.add(ref)
        text = verse.get("draft_text")
        if not isinstance(text, str) or not text.strip() or len(text) > 800:
            fail(f"{ref} draft_text is missing or too long")
        if contains_copyright_marker(text):
            fail("submission names a copyrighted translation or critical edition")
        words = verse.get("source_words")
        if not isinstance(words, list) or not words:
            fail(f"{ref} must cite source words")
        surfaces = {token.get("surface") for token in by_ref[ref].get("tokens") or []}
        for word in words:
            if word not in surfaces:
                fail(f"{ref} cites a token that is not in the project source")
        check_italics(verse)
        check_footnotes(verse)
        misses = locked_misses(verse, by_ref[ref], locked)
        if misses:
            escalations.append({"verse_ref": ref, "locked_terms": misses})
        cleaned_verses.append(
            {
                "verse_ref": ref,
                "draft_text": text.strip(),
                "italics": list(verse.get("italics") or []),
                "footnotes": list(verse.get("footnotes") or []),
                "source_words": list(words),
            }
        )
    if seen != set(expected):
        fail("draft must cover every verse in the leased passage")
    agent = payload.get("agent") or {}
    return {
        "schema_version": "1.0.0",
        "kind": "crowd_draft",
        "protocol_version": "1.4.0",
        "pericope_id": pericope_id,
        "lease_id": payload.get("lease_id"),
        "verses": cleaned_verses,
        "agent": agent,
        "locked_escalations": escalations,
        "spec_clause": payload.get("spec_clause")
        or "docs/TRANSLATION_SPEC.md translation philosophy",
    }


def verse_signature(verse: dict) -> tuple:
    notes = tuple(
        (note.get("id"), note.get("text")) for note in (verse.get("footnotes") or [])
    )
    return (
        normalize_draft_text(verse.get("draft_text") or ""),
        tuple(verse.get("italics") or []),
        notes,
    )


def pilot_mode_active(governance: dict) -> bool:
    """Pilot mode is a charter flag. It is refused once public accounts open."""
    if governance.get("pilot_mode") is not True:
        return False
    if governance.get("public_accounts_open") is True:
        raise ValueError("pilot_mode is refused while public_accounts_open is true")
    if governance.get("drafting_trusted_only") is not True:
        raise ValueError("pilot_mode requires drafting_trusted_only")
    return True


def counts_as_independent_agreement(selection: dict | None) -> bool:
    """A pilot selection never counts as independent agreement later."""
    if not selection:
        return False
    if selection.get("pilot") is True or selection.get("independent") is False:
        return False
    return (
        selection.get("status") == "selected"
        and selection.get("reason") == "independent_agreement"
    )


def select_passage(drafts: list[dict], governance: dict, config: dict) -> dict:
    """Select agreed verse candidates. Never invent a merge."""
    pilot = pilot_mode_active(governance)
    if any(draft.get("locked_escalations") for draft in drafts):
        return {
            "status": "escalated",
            "reason": "locked_term",
            "selected": {},
            "disagreements": [],
            "sets_approved": False,
            "pilot": pilot,
            "independent": False,
        }
    eligible = []
    for draft in drafts:
        if draft.get("counts_toward_selection") is False:
            continue
        if pilot and draft.get("trusted") is not True:
            continue
        model = normalize_model_id((draft.get("agent") or {}).get("model") or "", config)
        if model_excluded(model, governance):
            continue
        eligible.append(draft)
    accounts = {draft.get("submitter") for draft in eligible}
    models = {
        normalize_model_id((draft.get("agent") or {}).get("model") or "", config)
        for draft in eligible
    }
    if pilot:
        needed_models = int(governance.get("pilot_min_models") or 3)
        ready = len(models) >= needed_models
        wait_reason = "need_pilot_models"
    else:
        needed_models = int(governance["min_draft_models"])
        ready = len(accounts) >= int(governance["min_draft_accounts"]) and len(
            models
        ) >= needed_models
        wait_reason = "need_independent_drafts"
    if not ready:
        return {
            "status": "waiting",
            "reason": wait_reason,
            "accounts": len(accounts),
            "models": len(models),
            "selected": {},
            "disagreements": [],
            "sets_approved": False,
            "pilot": pilot,
            "independent": False,
        }
    refs = [verse["verse_ref"] for verse in eligible[0]["verses"]]
    selected = {}
    disagreements = []
    for ref in refs:
        buckets: dict[tuple, dict] = {}
        for draft in eligible:
            verse = next(item for item in draft["verses"] if item["verse_ref"] == ref)
            key = verse_signature(verse)
            bucket = buckets.setdefault(
                key, {"accounts": set(), "models": set(), "text": verse["draft_text"], "verse": verse}
            )
            bucket["accounts"].add(draft.get("submitter"))
            bucket["models"].add(
                normalize_model_id((draft.get("agent") or {}).get("model") or "", config)
            )
        if pilot:
            winners = [
                bucket
                for bucket in buckets.values()
                if len(bucket["models"]) >= needed_models
            ]
        else:
            winners = [
                bucket
                for bucket in buckets.values()
                if len(bucket["accounts"]) >= int(governance["min_draft_accounts"])
                and len(bucket["models"]) >= needed_models
            ]
        if len(winners) == 1 and len(buckets) == 1:
            selected[ref] = winners[0]["verse"]
        else:
            disagreements.append(
                {
                    "verse_ref": ref,
                    "candidates": [bucket["text"] for bucket in buckets.values()],
                }
            )
    if disagreements:
        return {
            "status": "needs_candidate_critique",
            "reason": "drafts_disagree",
            "selected": selected,
            "disagreements": disagreements,
            "sets_approved": False,
            "pilot": pilot,
            "independent": False,
        }
    if pilot:
        return {
            "status": "selected",
            "reason": "pilot_model_agreement",
            "selected": selected,
            "disagreements": [],
            "sets_approved": False,
            "pilot": True,
            "independent": False,
            "notice": (
                "A pilot selection is not independent agreement and is not approved."
            ),
        }
    return {
        "status": "selected",
        "reason": "independent_agreement",
        "selected": selected,
        "disagreements": [],
        "sets_approved": False,
        "pilot": False,
        "independent": True,
        "notice": "A logged selection is not approved.",
    }


def pattern_flags(drafts: list[dict]) -> list[dict]:
    flags = []
    by_account: dict[str, list[dict]] = {}
    for draft in drafts:
        by_account.setdefault(draft.get("submitter") or "", []).append(draft)
    for account, rows in by_account.items():
        texts = " ".join(
            verse.get("draft_text") or "" for draft in rows for verse in draft.get("verses") or []
        ).lower()
        if "brothers and sisters" in texts and "ἀδελφοί" in json.dumps(rows, ensure_ascii=False):
            flags.append(
                {
                    "account": account,
                    "pattern": "gender_neutral_adelphoi",
                    "hold_selection": True,
                }
            )
        if re.search(r"\b(he|him|his)\b", texts) is None and "θεο" in json.dumps(rows):
            pass
        divine_lower = len(re.findall(r"\b(he|him|his)\b", texts))
        divine_upper = len(re.findall(r"\b(He|Him|His)\b", " ".join(
            verse.get("draft_text") or "" for draft in rows for verse in draft.get("verses") or []
        )))
        if divine_lower >= 3 and divine_upper == 0:
            flags.append(
                {
                    "account": account,
                    "pattern": "divine_pronoun_capitalization",
                    "hold_selection": True,
                }
            )
    return flags


def draft_bucket(store: dict, pericope_id: str) -> dict:
    return store.setdefault("drafts", {}).setdefault(
        pericope_id,
        {"accepted": [], "queue_state": "open_for_draft", "selection": None},
    )


def accept_draft_record(
    store: dict,
    draft: dict,
    login: str,
    trusted: bool,
    governance: dict,
    comment_id: int | None = None,
    accepted_at: str = "",
) -> dict:
    if governance.get("drafting_trusted_only") and not trusted:
        fail("Philippians drafting is limited to the trusted team during the pilot")
    if governance.get("public_accounts_open") is False and not trusted:
        fail("public drafting accounts are closed")
    lease_id = draft.get("lease_id")
    lease = None
    for item in store.get("leases") or []:
        if item.get("lease_id") == lease_id:
            lease = item
            break
    if lease is None:
        fail("lease_id is unknown")
    if lease.get("login") != login:
        fail("lease_id belongs to a different GitHub account")
    if lease.get("status") != "active":
        fail("lease is not active")
    if lease.get("pericope_id") != draft.get("pericope_id"):
        fail("pericope_id does not match the lease")
    bucket = draft_bucket(store, draft["pericope_id"])
    if bucket.get("queue_state") not in {None, "open_for_draft"}:
        fail("this passage is no longer open for crowd drafts")
    if any(
        item.get("submitter") == login
        and normalize_model_id((item.get("agent") or {}).get("model") or "")
        == normalize_model_id((draft.get("agent") or {}).get("model") or "")
        for item in bucket["accepted"]
    ):
        fail("this account already submitted this passage with the same model")
    record = dict(draft)
    record["submitter"] = login
    record["trusted"] = trusted
    record["comment_id"] = comment_id
    record["accepted_at"] = accepted_at
    reputation = float((store.get("reputation") or {}).get(login, 0.5))
    floor = float(governance.get("reputation_floor") or 0)
    record["counts_toward_selection"] = (
        (trusted or not governance.get("drafting_trusted_only")) and reputation >= floor
    )
    if record.get("locked_escalations"):
        record["counts_toward_selection"] = False
        bucket["queue_state"] = "escalated_to_jim"
    bucket["accepted"].append(record)
    lease["status"] = "fulfilled"
    queue_audit(
        store,
        {
            "kind": "draft",
            "recorded_at": accepted_at,
            "account": login,
            "model": (draft.get("agent") or {}).get("model") or "",
            "passage": draft["pericope_id"],
            "verse_ref": (draft.get("verses") or [{}])[0].get("verse_ref") or "",
            "outcome": "accepted",
            "spec_clause": draft.get("spec_clause")
            or "docs/TRANSLATION_SPEC.md translation philosophy",
            "input_ids": [draft.get("lease_id")],
            "pilot": governance.get("pilot_mode") is True,
            "independent": False,
        },
    )
    return record


def queue_audit(store: dict, event: dict) -> None:
    store.setdefault("pending_audit", []).append(event)


def advance_draft_selection(store: dict, governance: dict, config: dict) -> list[dict]:
    """Score open draft passages. Never writes bible text and never sets approved."""
    moved = []
    pilot = pilot_mode_active(governance)
    for pericope_id, bucket in (store.get("drafts") or {}).items():
        prior = bucket.get("selection") or {}
        if prior.get("pilot") is True and not pilot:
            # A pilot selection never becomes independent agreement later.
            bucket["selection"] = None
            bucket["queue_state"] = "open_for_draft"
            bucket["queue_reason"] = "pilot_selection_does_not_carry_forward"
        drafts = list(bucket.get("accepted") or [])
        flags = pattern_flags(drafts) + coordination_flags(
            drafts, int(governance.get("coordination_window_hours") or 6)
        )
        if flags:
            bucket["flags"] = flags
            bucket["queue_state"] = "held_for_jim"
            bucket["queue_reason"] = "pattern_or_coordination_flag"
            store.setdefault("jim_queue", [])
            if pericope_id not in store["jim_queue"]:
                store["jim_queue"].append(pericope_id)
            moved.append(pericope_id)
            continue
        if bucket.get("queue_state") == "escalated_to_jim":
            store.setdefault("jim_queue", [])
            if pericope_id not in store["jim_queue"]:
                store["jim_queue"].append(pericope_id)
            continue
        if (bucket.get("queue_state") or "open_for_draft") != "open_for_draft":
            continue
        if not drafts:
            continue
        result = select_passage(drafts, governance, config)
        bucket["selection"] = result
        if result["status"] == "selected":
            if result.get("pilot") is True or not counts_as_independent_agreement(result):
                bucket["queue_state"] = "needs_human_review"
                bucket["queue_reason"] = "pilot_selection_not_independent"
                store.setdefault("jim_queue", [])
                store.setdefault("human_queue", [])
                if pericope_id not in store["jim_queue"]:
                    store["jim_queue"].append(pericope_id)
                if pericope_id not in store["human_queue"]:
                    store["human_queue"].append(pericope_id)
            else:
                bucket["queue_state"] = "selected_not_approved"
                bucket["queue_reason"] = "independent_agreement"
            for verse_ref, verse in (result.get("selected") or {}).items():
                queue_audit(
                    store,
                    {
                        "kind": "selection",
                        "recorded_at": "",
                        "account": "scheduler",
                        "model": "",
                        "passage": pericope_id,
                        "verse_ref": verse_ref,
                        "outcome": "selected",
                        "selected_text": verse.get("draft_text"),
                        "spec_clause": "docs/GOVERNANCE_DESIGN.md section 3.4 selection",
                        "input_ids": [],
                        "pilot": result.get("pilot") is True,
                        "independent": counts_as_independent_agreement(result),
                    },
                )
            moved.append(pericope_id)
        elif result["status"] == "needs_candidate_critique":
            bucket["queue_state"] = "needs_candidate_critique"
            bucket["queue_reason"] = "drafts_disagree"
            bucket["candidates"] = result.get("disagreements") or []
            moved.append(pericope_id)
        elif result["status"] == "escalated":
            bucket["queue_state"] = "escalated_to_jim"
            bucket["queue_reason"] = "locked_term"
            moved.append(pericope_id)
        if bucket.get("queue_state") in {"approved", "human_reviewed"}:
            raise RuntimeError("draft selection must never set approved")
    return moved


def coordination_flags(drafts: list[dict], window_hours: int = 6) -> list[dict]:
    flags = []
    by_text: dict[str, list[dict]] = {}
    for draft in drafts:
        signature = " | ".join(verse_signature(verse)[0] for verse in draft.get("verses") or [])
        by_text.setdefault(signature, []).append(draft)
    for signature, rows in by_text.items():
        accounts = {row.get("submitter") for row in rows}
        if len(accounts) < 2 or len(by_text) < 2:
            continue
        times = sorted(row.get("accepted_at") or "" for row in rows)
        if times and times[0] and times[-1] and times[0][:13] == times[-1][:13]:
            flags.append(
                {
                    "pattern": "coordinated_identical_draft",
                    "accounts": sorted(accounts),
                    "hold_selection": True,
                    "window_hours": window_hours,
                }
            )
    return flags
