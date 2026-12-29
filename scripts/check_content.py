#!/usr/bin/env python3
"""Fail-closed validator for canonical MABT Bible JSON.

Checks schema fields, review status, placeholder prefixes, and Greek or
Hebrew script in any verse that carries draft text. Uses only the standard
library.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCHEMA_VERSION = "1.0.0"
REVIEW_STATUSES = {"draft", "ai_critiqued", "human_reviewed", "approved"}
CATALOG_STATUSES = {"not_started", "draft", "partial_draft", "ai_critiqued"}
BOOK_REQUIRED = (
    "schema_version",
    "book_id",
    "book_name",
    "testament",
    "source_edition",
    "versification",
    "verses",
)
VERSE_REQUIRED = (
    "id",
    "book_id",
    "chapter",
    "verse",
    "source",
    "draft_text",
    "italics",
    "footnotes",
    "provenance",
    "review",
)
PLACEHOLDER_PREFIX = "Translation of "
GREEK_HEBREW_RE = re.compile(
    r"[\u0370-\u03FF\u1F00-\u1FFF\u0590-\u05FF]"
)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class CheckError(Exception):
    pass


def fail(message: str) -> None:
    raise CheckError(message)


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{path}: cannot read JSON ({exc})")


def require_dict(value, label: str) -> dict:
    if not isinstance(value, dict):
        fail(f"{label}: expected object")
    return value


def require_list(value, label: str) -> list:
    if not isinstance(value, list):
        fail(f"{label}: expected array")
    return value


def check_text_safety(text: str, label: str) -> None:
    if not isinstance(text, str):
        fail(f"{label}: expected string")
    if PLACEHOLDER_PREFIX in text:
        fail(f"{label}: placeholder prefix {PLACEHOLDER_PREFIX!r} is not allowed")
    if GREEK_HEBREW_RE.search(text):
        fail(f"{label}: Greek or Hebrew script is not allowed in draft text")


def check_optional_date(value, label: str) -> None:
    if value is None:
        return
    if not isinstance(value, str) or not DATE_RE.match(value):
        fail(f"{label}: expected YYYY-MM-DD or null")


def check_verse(verse: dict, book_id: str, path: Path) -> None:
    label = f"{path}:{verse.get('id', '?')}"
    for field in VERSE_REQUIRED:
        if field not in verse:
            fail(f"{label}: missing field {field}")

    if verse["book_id"] != book_id:
        fail(f"{label}: book_id does not match file")
    if not isinstance(verse["chapter"], int) or verse["chapter"] < 1:
        fail(f"{label}: chapter must be a positive integer")
    if not isinstance(verse["verse"], int) or verse["verse"] < 1:
        fail(f"{label}: verse must be a positive integer")
    expected_id = f"{book_id}.{verse['chapter']}.{verse['verse']}"
    if verse["id"] != expected_id:
        fail(f"{label}: id must be {expected_id}")

    source = require_dict(verse["source"], f"{label}.source")
    if not source.get("edition") or not source.get("reference"):
        fail(f"{label}: source.edition and source.reference are required")

    check_text_safety(verse["draft_text"], f"{label}.draft_text")
    if not verse["draft_text"].strip():
        fail(f"{label}: draft_text is empty")

    italics = require_list(verse["italics"], f"{label}.italics")
    for index, item in enumerate(italics):
        if not isinstance(item, str):
            fail(f"{label}.italics[{index}]: expected string")

    footnotes = require_list(verse["footnotes"], f"{label}.footnotes")
    for index, note in enumerate(footnotes):
        note = require_dict(note, f"{label}.footnotes[{index}]")
        if not note.get("id") or "text" not in note:
            fail(f"{label}.footnotes[{index}]: id and text are required")
        check_text_safety(note["text"], f"{label}.footnotes[{index}].text")

    provenance = require_dict(verse["provenance"], f"{label}.provenance")
    for field in ("model", "prompt_version", "date"):
        if field not in provenance:
            fail(f"{label}: missing provenance.{field}")
    if not isinstance(provenance["model"], str) or not provenance["model"]:
        fail(f"{label}: provenance.model is required")
    if not isinstance(provenance["prompt_version"], str) or not provenance["prompt_version"]:
        fail(f"{label}: provenance.prompt_version is required")
    check_optional_date(provenance["date"], f"{label}.provenance.date")

    review = require_dict(verse["review"], f"{label}.review")
    for field in ("status", "reviewer", "approval_date"):
        if field not in review:
            fail(f"{label}: missing review.{field}")
    status = review["status"]
    if status not in REVIEW_STATUSES:
        fail(f"{label}: invalid review.status {status!r}")
    check_optional_date(review["approval_date"], f"{label}.review.approval_date")
    if status in {"human_reviewed", "approved"} and not review["reviewer"]:
        fail(f"{label}: {status} requires review.reviewer")
    if status == "approved" and not review["approval_date"]:
        fail(f"{label}: approved requires review.approval_date")


def check_book(path: Path) -> dict:
    book = require_dict(load_json(path), str(path))
    for field in BOOK_REQUIRED:
        if field not in book:
            fail(f"{path}: missing field {field}")
    if book["schema_version"] != SCHEMA_VERSION:
        fail(f"{path}: schema_version must be {SCHEMA_VERSION}")
    if book["testament"] not in {"OT", "NT"}:
        fail(f"{path}: testament must be OT or NT")
    verses = require_list(book["verses"], f"{path}.verses")
    seen = set()
    for verse in verses:
        verse = require_dict(verse, f"{path}.verses[]")
        check_verse(verse, book["book_id"], path)
        key = (verse["chapter"], verse["verse"])
        if key in seen:
            fail(f"{path}: duplicate verse {key}")
        seen.add(key)
    return book


def check_catalog(path: Path, books: dict[str, dict]) -> None:
    catalog = require_dict(load_json(path), str(path))
    if catalog.get("schema_version") != SCHEMA_VERSION:
        fail(f"{path}: schema_version must be {SCHEMA_VERSION}")
    entries = require_list(catalog.get("books"), f"{path}.books")
    seen = set()
    for entry in entries:
        entry = require_dict(entry, f"{path}.books[]")
        book_id = entry.get("book_id")
        if not book_id:
            fail(f"{path}: catalog entry missing book_id")
        if book_id in seen:
            fail(f"{path}: duplicate catalog book_id {book_id}")
        seen.add(book_id)
        status = entry.get("status")
        if status not in CATALOG_STATUSES:
            fail(f"{path}: invalid catalog status for {book_id}")
        available = bool(entry.get("available"))
        if available and book_id not in books:
            fail(f"{path}: {book_id} is available but data/bible/{book_id}.json is missing")
        if not available and book_id in books:
            fail(f"{path}: {book_id} has a book file but is not marked available")
        if available:
            chapters = {verse["chapter"] for verse in books[book_id]["verses"]}
            listed = set(entry.get("chapters_available") or [])
            if chapters != listed:
                fail(
                    f"{path}: {book_id} chapters_available {sorted(listed)} "
                    f"does not match verse chapters {sorted(chapters)}"
                )


def check_tree(root: Path) -> list[str]:
    bible = root / "data" / "bible"
    catalog_path = bible / "catalog.json"
    if not catalog_path.exists():
        fail(f"missing {catalog_path}")

    books = {}
    messages = []
    for path in sorted(bible.glob("*.json")):
        if path.name == "catalog.json":
            continue
        book = check_book(path)
        books[book["book_id"]] = book
        messages.append(f"ok {path.relative_to(root)} ({len(book['verses'])} verses)")
    check_catalog(catalog_path, books)
    messages.append(f"ok {catalog_path.relative_to(root)}")
    return messages


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repository root",
    )
    args = parser.parse_args(argv)
    try:
        for message in check_tree(args.root):
            print(message)
    except CheckError as exc:
        print(f"content check failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
