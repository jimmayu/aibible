#!/usr/bin/env python3
"""Extract verse records from a rendered MABT book HTML page.

Uses only the Python standard library. The recovered records follow
docs/DATA_SCHEMA.md and are marked review.status = draft.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

VERSE_RE = re.compile(
    r'<span class="verse[^"]*" id=v(\d+)-(\d+)>(.*?)</span>',
    re.S,
)
FOOTNOTE_RE = re.compile(
    r'<li id=fn-c(\d+)-v(\d+)-([^>\s]+)[^>]*>.*?<div>(.*?)<a href=',
    re.S,
)
EM_RE = re.compile(r"<em class=supplied>(.*?)</em>", re.S)
SUP_RE = re.compile(r"<sup[^>]*>.*?</sup>", re.S)
FN_LINK_RE = re.compile(r"<a [^>]*footnote-ref[^>]*>.*?</a>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")

BOOK_META = {
    "daniel": {
        "book_name": "Daniel",
        "testament": "OT",
        "source_edition": "Unicode/XML Leningrad Codex (UXLC)",
        "versification": "recovered_html",
    },
    "ephesians": {
        "book_name": "Ephesians",
        "testament": "NT",
        "source_edition": "Robinson-Pierpont Byzantine Majority Text (2018)",
        "versification": "english",
    },
    "matthew": {
        "book_name": "Matthew",
        "testament": "NT",
        "source_edition": "Robinson-Pierpont Byzantine Majority Text (2018)",
        "versification": "english",
    },
}


def collapse(text: str) -> str:
    return SPACE_RE.sub(" ", html.unescape(text)).strip()


def verse_html_to_draft(inner: str) -> tuple[str, list[str]]:
    italics: list[str] = []

    def keep_em(match: re.Match[str]) -> str:
        word = collapse(TAG_RE.sub("", match.group(1)))
        italics.append(word)
        return f"*{word}*"

    text = SUP_RE.sub("", inner)
    text = FN_LINK_RE.sub("", text)
    text = EM_RE.sub(keep_em, text)
    text = TAG_RE.sub("", text)
    return collapse(text), italics


def footnote_html_to_text(inner: str) -> str:
    text = TAG_RE.sub("", inner)
    return collapse(text)


def extract_footnotes(page: str) -> dict[tuple[int, int], list[dict[str, str]]]:
    notes: dict[tuple[int, int], list[dict[str, str]]] = {}
    for match in FOOTNOTE_RE.finditer(page):
        chapter = int(match.group(1))
        verse = int(match.group(2))
        note_id = match.group(3)
        text = footnote_html_to_text(match.group(4))
        notes.setdefault((chapter, verse), []).append({"id": note_id, "text": text})
    return notes


def extract_verses(page: str) -> list[tuple[int, int, str, list[str]]]:
    verses = []
    for match in VERSE_RE.finditer(page):
        chapter = int(match.group(1))
        verse = int(match.group(2))
        draft, italics = verse_html_to_draft(match.group(3))
        verses.append((chapter, verse, draft, italics))
    return verses


def build_book(
    page: str,
    book_id: str,
    provenance_notes: str,
    chapters: set[int] | None = None,
) -> dict:
    if book_id not in BOOK_META:
        raise SystemExit(f"unsupported book_id: {book_id}")
    meta = BOOK_META[book_id]
    footnotes = extract_footnotes(page)
    records = []
    for chapter, verse, draft, italics in extract_verses(page):
        if chapters is not None and chapter not in chapters:
            continue
        if draft.startswith("Translation of "):
            continue
        records.append(
            {
                "id": f"{book_id}.{chapter}.{verse}",
                "book_id": book_id,
                "chapter": chapter,
                "verse": verse,
                "source": {
                    "edition": meta["source_edition"],
                    "reference": f"{meta['book_name']} {chapter}:{verse}",
                },
                "draft_text": draft,
                "italics": italics,
                "footnotes": footnotes.get((chapter, verse), []),
                "provenance": {
                    "model": "unknown",
                    "prompt_version": "unknown",
                    "date": None,
                    "notes": provenance_notes,
                },
                "review": {
                    "status": "draft",
                    "reviewer": None,
                    "approval_date": None,
                },
            }
        )
    book = {
        "schema_version": "1.0.0",
        "book_id": book_id,
        "book_name": meta["book_name"],
        "testament": meta["testament"],
        "source_edition": meta["source_edition"],
        "versification": meta["versification"],
        "verses": records,
    }
    return book


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", required=True, type=Path)
    parser.add_argument("--book-id", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument(
        "--chapters",
        help="Comma-separated chapter numbers to keep. Default: all chapters.",
    )
    parser.add_argument(
        "--notes",
        default="Recovered from rendered HTML, original model/prompt unknown.",
    )
    args = parser.parse_args(argv)

    page = args.html.read_text(encoding="utf-8")
    chapters = None
    if args.chapters:
        chapters = {int(part) for part in args.chapters.split(",") if part.strip()}
    book = build_book(page, args.book_id, args.notes, chapters)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(book, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.out} ({len(book['verses'])} verses)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
