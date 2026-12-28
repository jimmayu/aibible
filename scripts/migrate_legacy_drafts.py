#!/usr/bin/env python3
"""Build canonical data/bible JSON from legacy drafts and rendered HTML.

This script is reproducible and uses only the Python standard library.
It does not change translation wording. Recovered records stay review.status
= draft because the repository has no complete human review records.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from extract_rendered_book import build_book  # noqa: E402

CATALOG_BOOKS = [
    ("genesis", "Genesis", "OT"),
    ("exodus", "Exodus", "OT"),
    ("leviticus", "Leviticus", "OT"),
    ("numbers", "Numbers", "OT"),
    ("deuteronomy", "Deuteronomy", "OT"),
    ("joshua", "Joshua", "OT"),
    ("judges", "Judges", "OT"),
    ("ruth", "Ruth", "OT"),
    ("1-samuel", "1 Samuel", "OT"),
    ("2-samuel", "2 Samuel", "OT"),
    ("1-kings", "1 Kings", "OT"),
    ("2-kings", "2 Kings", "OT"),
    ("1-chronicles", "1 Chronicles", "OT"),
    ("2-chronicles", "2 Chronicles", "OT"),
    ("ezra", "Ezra", "OT"),
    ("nehemiah", "Nehemiah", "OT"),
    ("esther", "Esther", "OT"),
    ("job", "Job", "OT"),
    ("psalms", "Psalms", "OT"),
    ("proverbs", "Proverbs", "OT"),
    ("ecclesiastes", "Ecclesiastes", "OT"),
    ("song-of-solomon", "Song of Solomon", "OT"),
    ("isaiah", "Isaiah", "OT"),
    ("jeremiah", "Jeremiah", "OT"),
    ("lamentations", "Lamentations", "OT"),
    ("ezekiel", "Ezekiel", "OT"),
    ("daniel", "Daniel", "OT"),
    ("hosea", "Hosea", "OT"),
    ("joel", "Joel", "OT"),
    ("amos", "Amos", "OT"),
    ("obadiah", "Obadiah", "OT"),
    ("jonah", "Jonah", "OT"),
    ("micah", "Micah", "OT"),
    ("nahum", "Nahum", "OT"),
    ("habakkuk", "Habakkuk", "OT"),
    ("zephaniah", "Zephaniah", "OT"),
    ("haggai", "Haggai", "OT"),
    ("zechariah", "Zechariah", "OT"),
    ("malachi", "Malachi", "OT"),
    ("matthew", "Matthew", "NT"),
    ("mark", "Mark", "NT"),
    ("luke", "Luke", "NT"),
    ("john", "John", "NT"),
    ("acts", "Acts", "NT"),
    ("romans", "Romans", "NT"),
    ("1-corinthians", "1 Corinthians", "NT"),
    ("2-corinthians", "2 Corinthians", "NT"),
    ("galatians", "Galatians", "NT"),
    ("ephesians", "Ephesians", "NT"),
    ("philippians", "Philippians", "NT"),
    ("colossians", "Colossians", "NT"),
    ("1-thessalonians", "1 Thessalonians", "NT"),
    ("2-thessalonians", "2 Thessalonians", "NT"),
    ("1-timothy", "1 Timothy", "NT"),
    ("2-timothy", "2 Timothy", "NT"),
    ("titus", "Titus", "NT"),
    ("philemon", "Philemon", "NT"),
    ("hebrews", "Hebrews", "NT"),
    ("james", "James", "NT"),
    ("1-peter", "1 Peter", "NT"),
    ("2-peter", "2 Peter", "NT"),
    ("1-john", "1 John", "NT"),
    ("2-john", "2 John", "NT"),
    ("3-john", "3 John", "NT"),
    ("jude", "Jude", "NT"),
    ("revelation", "Revelation", "NT"),
]


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def legacy_path(name: str) -> Path:
    archived = ROOT / "data" / "archive" / "legacy" / name
    if archived.exists():
        return archived
    return ROOT / "data" / name


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def verse_record(
    book_id: str,
    book_name: str,
    edition: str,
    chapter: int,
    verse: int,
    draft_text: str,
    italics: list,
    footnotes: list,
    notes: str,
) -> dict:
    return {
        "id": f"{book_id}.{chapter}.{verse}",
        "book_id": book_id,
        "chapter": chapter,
        "verse": verse,
        "source": {
            "edition": edition,
            "reference": f"{book_name} {chapter}:{verse}",
        },
        "draft_text": draft_text,
        "italics": list(italics or []),
        "footnotes": footnotes,
        "provenance": {
            "model": "unknown",
            "prompt_version": "unknown",
            "date": None,
            "notes": notes,
        },
        "review": {
            "status": "draft",
            "reviewer": None,
            "approval_date": None,
        },
    }


def footnotes_from_html(html_book: dict) -> dict[tuple[int, int], list]:
    found = {}
    for verse in html_book["verses"]:
        if verse["footnotes"]:
            found[(verse["chapter"], verse["verse"])] = verse["footnotes"]
    return found


def migrate_ephesians(html_path: Path) -> dict:
    edition = "Robinson-Pierpont Byzantine Majority Text (2018)"
    html_book = build_book(
        html_path.read_text(encoding="utf-8"),
        "ephesians",
        "Recovered from rendered HTML, original model/prompt unknown.",
    )
    html_notes = footnotes_from_html(html_book)
    verses = []

    for chapter, filename in ((1, "ephesians_ch1_verified.json"), (2, "ephesians_ch2_verified.json")):
        legacy = load_json(legacy_path(filename))
        for key in sorted(legacy, key=lambda item: tuple(int(part) for part in item.split(":"))):
            ch_s, vs_s = key.split(":")
            ch, vs = int(ch_s), int(vs_s)
            item = legacy[key]
            verses.append(
                verse_record(
                    "ephesians",
                    "Ephesians",
                    edition,
                    ch,
                    vs,
                    item["translated"],
                    item.get("italics") or [],
                    html_notes.get((ch, vs), item.get("footnotes") or []),
                    "Migrated from legacy verified JSON. Original model and prompt unknown.",
                )
            )

    for verse in html_book["verses"]:
        if verse["chapter"] >= 3:
            verse["provenance"]["notes"] = (
                "Recovered from rendered HTML, original model/prompt unknown."
            )
            verses.append(verse)

    return {
        "schema_version": "1.0.0",
        "book_id": "ephesians",
        "book_name": "Ephesians",
        "testament": "NT",
        "source_edition": edition,
        "versification": "english",
        "notes": (
            "Chapters 1-2 keep legacy verified JSON wording. Chapters 3-6 were "
            "recovered from rendered HTML. All chapters are unreviewed drafts."
        ),
        "verses": verses,
    }


def migrate_matthew() -> dict:
    edition = "Robinson-Pierpont Byzantine Majority Text (2018)"
    legacy = load_json(legacy_path("matthew_ch1_verified.json"))
    verses = []
    for item in legacy["chapters"][0]["verses"]:
        verses.append(
            verse_record(
                "matthew",
                "Matthew",
                edition,
                1,
                item["verse"],
                item["text"],
                item.get("italics") or [],
                item.get("footnotes") or [],
                "Migrated from legacy verified JSON. Original model and prompt unknown.",
            )
        )
    return {
        "schema_version": "1.0.0",
        "book_id": "matthew",
        "book_name": "Matthew",
        "testament": "NT",
        "source_edition": edition,
        "versification": "english",
        "notes": "Chapter 1 is an unreviewed draft. Chapters 2-28 are not yet translated.",
        "verses": verses,
    }


def migrate_daniel(html_path: Path) -> dict:
    book = build_book(
        html_path.read_text(encoding="utf-8"),
        "daniel",
        "Recovered from rendered HTML, original model/prompt unknown.",
    )
    book["notes"] = (
        "Recovered from rendered HTML, original model/prompt unknown. "
        "The HTML contains 361 verses because chapter numbering is mixed: "
        "chapter 3 follows Hebrew numbering (33 verses) while chapters 4 and 5 "
        "follow English numbering (37 and 31 verses), and chapter 6 follows "
        "Hebrew numbering (29 verses). English and Hebrew Daniel both have 357 "
        "verses. The recovered draft keeps the HTML numbering and wording."
    )
    return book


def build_catalog() -> dict:
    available = {
        "daniel": {
            "status": "draft",
            "available": True,
            "chapters_available": list(range(1, 13)),
            "notes": "Unreviewed draft recovered from rendered HTML.",
        },
        "matthew": {
            "status": "partial_draft",
            "available": True,
            "chapters_available": [1],
            "notes": "Chapter 1 is an unreviewed draft. Chapters 2-28 are not yet translated.",
        },
        "ephesians": {
            "status": "draft",
            "available": True,
            "chapters_available": [1, 2, 3, 4, 5, 6],
            "notes": "Unreviewed draft. Chapters 1-2 come from legacy verified JSON. Chapters 3-6 come from rendered HTML.",
        },
    }
    books = []
    for book_id, book_name, testament in CATALOG_BOOKS:
        entry = {
            "book_id": book_id,
            "book_name": book_name,
            "testament": testament,
            "status": "not_started",
            "available": False,
            "chapters_available": [],
            "notes": "",
        }
        entry.update(available.get(book_id, {}))
        books.append(entry)
    return {"schema_version": "1.0.0", "books": books}


def main() -> int:
    archive = ROOT / "data" / "archive" / "rendered"
    daniel_html = archive / "daniel.html"
    ephesians_html = archive / "ephesians.html"

    if not daniel_html.exists() or not ephesians_html.exists():
        raise SystemExit("archived rendered HTML is missing; cannot migrate drafts")

    write_json(ROOT / "data" / "bible" / "daniel.json", migrate_daniel(daniel_html))
    write_json(ROOT / "data" / "bible" / "ephesians.json", migrate_ephesians(ephesians_html))
    write_json(ROOT / "data" / "bible" / "matthew.json", migrate_matthew())
    write_json(ROOT / "data" / "bible" / "catalog.json", build_catalog())
    print("wrote data/bible/daniel.json, ephesians.json, matthew.json, catalog.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
