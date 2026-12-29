"""Strict validation of draft and critique model output."""

from __future__ import annotations

import json
import re

from mabt.scripts_compat import copyright_markers

ITALICS_RE = re.compile(r"\*([^*]+)\*")
FOOTNOTE_ID_RE = re.compile(r"^[a-z]$")
GREEK_HEBREW_RE = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF\u0590-\u05FF]")
PLACEHOLDER_PREFIX = "Translation of "
FINDING_CATEGORIES = {
    "fidelity",
    "italics",
    "glossary",
    "footnote",
    "theology",
    "style",
    "copyright",
    "other",
}
DRAFT_VERSE_FIELDS = {"ref", "draft_text", "italics", "footnotes", "rationale"}
CRITIQUE_VERSE_FIELDS = {"ref", "findings"}
FINDING_FIELDS = {"category", "severity", "explanation", "proposed_rendering"}


class OutputError(ValueError):
    """Model output failed closed."""


def fail(message: str) -> None:
    raise OutputError(message)


FENCE_RE = re.compile(
    r"^```(?:json)?\s*\n?(.*?)\n?```$",
    re.DOTALL | re.IGNORECASE,
)


def extract_json_object(text: str) -> dict:
    if not isinstance(text, str) or not text.strip():
        fail("model output is empty")
    body = text.strip()
    fence = FENCE_RE.match(body)
    if fence:
        body = fence.group(1).strip()
    elif body.startswith("```"):
        fail("model output must be one JSON object, optionally in a single markdown fence")
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        fail("model output is not valid JSON")
    if not isinstance(payload, dict):
        fail("model output must be a JSON object")
    return payload


def _check_text(text: str, label: str, *, allow_source_script: bool = False) -> None:
    if not isinstance(text, str) or not text.strip():
        fail(f"{label} is empty")
    if PLACEHOLDER_PREFIX in text:
        fail(f"{label} contains the placeholder prefix")
    if not allow_source_script and GREEK_HEBREW_RE.search(text):
        fail(f"{label} contains Greek or Hebrew script")
    lowered = text.lower()
    for marker in copyright_markers():
        if marker in lowered:
            fail(f"{label} names a copyrighted translation or critical edition")


def _expected_refs(verses: list[dict]) -> list[str]:
    return [verse["published_ref"] for verse in verses]


def validate_draft_output(payload: dict, pericope_id: str, source_verses: list[dict], glossary: dict) -> list[dict]:
    if set(payload) != {"pericope_id", "verses"}:
        fail("draft output has missing or extra fields")
    if payload.get("pericope_id") != pericope_id:
        fail("draft pericope_id does not match the requested pericope")
    verses = payload.get("verses")
    if not isinstance(verses, list):
        fail("draft verses must be an array")
    expected = _expected_refs(source_verses)
    if len(verses) != len(expected):
        fail("draft verse coverage does not match the pericope")
    cleaned = []
    glossary_by_strong = {
        term["strong"]: term
        for term in glossary.get("terms", [])
        if term.get("strong")
    }
    for index, (item, source) in enumerate(zip(verses, source_verses)):
        if not isinstance(item, dict) or set(item) != DRAFT_VERSE_FIELDS:
            fail(f"draft verse {index} has missing or extra fields")
        if item.get("ref") != expected[index]:
            fail(f"draft verse coverage mismatch at {expected[index]}")
        _check_text(item["draft_text"], f"{item['ref']} draft_text")
        _check_text(item["rationale"], f"{item['ref']} rationale", allow_source_script=True)
        italics = item.get("italics")
        if not isinstance(italics, list) or not all(isinstance(word, str) for word in italics):
            fail(f"{item['ref']} italics must be an array of strings")
        marked = ITALICS_RE.findall(item["draft_text"])
        if marked != italics:
            fail(f"{item['ref']} italics list does not match draft_text markers")
        footnotes = item.get("footnotes")
        if not isinstance(footnotes, list):
            fail(f"{item['ref']} footnotes must be an array")
        seen_ids = set()
        note_text = []
        for note in footnotes:
            if not isinstance(note, dict) or set(note) != {"id", "text"}:
                fail(f"{item['ref']} footnote has missing or extra fields")
            if not FOOTNOTE_ID_RE.match(str(note.get("id") or "")):
                fail(f"{item['ref']} footnote id must be a lowercase letter")
            if note["id"] in seen_ids:
                fail(f"{item['ref']} duplicate footnote id")
            seen_ids.add(note["id"])
            _check_text(note["text"], f"{item['ref']} footnote {note['id']}")
            note_text.append(note["text"].lower())
        cleaned.append(item)
    return cleaned


GLOSSARY_ALTERNATIVES = {
    "346": ("to sum up", "sum up", "summed up", "sums up", "summing up"),
    "728": ("earnest", "down payment", "guarantee"),
    "2820": (
        "claimed as his possession",
        "claimed as God's possession",
        "claimed as possession",
    ),
    "5206": ("adoption as sons", "adoption as son"),
}


def _plain_english(text: str) -> str:
    return ITALICS_RE.sub(r"\1", text).lower()


def glossary_warnings(draft_verses: list[dict], source_verses: list[dict], glossary: dict) -> list[str]:
    """Return glossary misses. These warn; they do not reject a paid draft."""
    glossary_by_strong = {
        term["strong"]: term
        for term in glossary.get("terms", [])
        if term.get("strong")
    }
    warnings = []
    for item, source in zip(draft_verses, source_verses):
        english = _plain_english(item["draft_text"])
        notes = " ".join(note["text"].lower() for note in item.get("footnotes") or [])
        seen = set()
        for token in source["tokens"]:
            strong = token.get("strong")
            term = glossary_by_strong.get(strong)
            if not term or strong in seen:
                continue
            seen.add(strong)
            rendering = term["rendering"].lower()
            alternatives = GLOSSARY_ALTERNATIVES.get(strong, (rendering,))
            haystack = english + " " + notes
            if any(option.lower() in haystack for option in alternatives) or rendering in haystack:
                continue
            warnings.append(
                f"{item['ref']} may miss glossary rendering {term['rendering']!r} "
                f"for Strong's {strong}"
            )
    return warnings


def validate_critique_output(payload: dict, pericope_id: str, source_verses: list[dict]) -> dict:
    if set(payload) != {"pericope_id", "needs_revision", "verses"}:
        fail("critique output has missing or extra fields")
    if payload.get("pericope_id") != pericope_id:
        fail("critique pericope_id does not match the requested pericope")
    if not isinstance(payload.get("needs_revision"), bool):
        fail("critique needs_revision must be a boolean")
    verses = payload.get("verses")
    if not isinstance(verses, list):
        fail("critique verses must be an array")
    expected = _expected_refs(source_verses)
    if len(verses) != len(expected):
        fail("critique verse coverage does not match the pericope")
    blocking = False
    for index, item in enumerate(verses):
        if not isinstance(item, dict) or set(item) != CRITIQUE_VERSE_FIELDS:
            fail(f"critique verse {index} has missing or extra fields")
        if item.get("ref") != expected[index]:
            fail(f"critique verse coverage mismatch at {expected[index]}")
        findings = item.get("findings")
        if not isinstance(findings, list):
            fail(f"{item['ref']} findings must be an array")
        for finding in findings:
            if not isinstance(finding, dict) or set(finding) != FINDING_FIELDS:
                fail(f"{item['ref']} finding has missing or extra fields")
            if finding.get("category") not in FINDING_CATEGORIES:
                fail(f"{item['ref']} finding category is invalid")
            if finding.get("severity") not in {"blocking", "note"}:
                fail(f"{item['ref']} finding severity is invalid")
            _check_text(
                finding["explanation"],
                f"{item['ref']} finding explanation",
                allow_source_script=True,
            )
            rendering = finding.get("proposed_rendering")
            if rendering is not None:
                if not isinstance(rendering, str):
                    fail(f"{item['ref']} proposed_rendering must be a string or null")
                if rendering.strip():
                    _check_text(rendering, f"{item['ref']} proposed_rendering")
            if finding["severity"] == "blocking":
                blocking = True
    if payload["needs_revision"] != blocking:
        fail("critique needs_revision does not match blocking findings")
    return payload
