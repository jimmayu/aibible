"""Pericope segmentation checks."""

from __future__ import annotations

import json

from mabt.ingest import load_normalized
from mabt.paths import PERICOPE_DIR


class SegmentError(ValueError):
    """Raised when a segmentation file is incomplete or overlapping."""


def load_pericopes(book_id: str) -> dict:
    path = PERICOPE_DIR / f"{book_id}.json"
    if not path.is_file():
        raise SegmentError(f"missing segmentation file: {path}")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def verse_key(chapter: int, verse: int) -> tuple[int, int]:
    return (chapter, verse)


def parse_ref(ref: str) -> tuple[int, int]:
    chapter_s, verse_s = ref.split(":")
    return int(chapter_s), int(verse_s)


def iter_range(start: str, end: str, verses: list[dict]) -> list[dict]:
    start_key = parse_ref(start)
    end_key = parse_ref(end)
    selected = [
        verse
        for verse in verses
        if start_key <= verse_key(verse["chapter"], verse["verse"]) <= end_key
    ]
    if not selected:
        raise SegmentError(f"empty range {start}-{end}")
    if verse_key(selected[0]["chapter"], selected[0]["verse"]) != start_key:
        raise SegmentError(f"start verse missing: {start}")
    if verse_key(selected[-1]["chapter"], selected[-1]["verse"]) != end_key:
        raise SegmentError(f"end verse missing: {end}")
    return selected


def validate_segmentation(book_id: str) -> dict:
    source = load_normalized(book_id)
    plan = load_pericopes(book_id)
    if plan.get("book_id") != book_id:
        raise SegmentError("segmentation book_id mismatch")
    pericopes = plan.get("pericopes")
    if not isinstance(pericopes, list) or not pericopes:
        raise SegmentError("segmentation has no pericopes")

    covered: list[tuple[int, int]] = []
    expected_ids = []
    for index, pericope in enumerate(pericopes, start=1):
        pericope_id = pericope.get("pericope_id")
        expected = f"{book_id}.p{index:02d}"
        if pericope_id != expected:
            raise SegmentError(f"expected {expected}, found {pericope_id}")
        expected_ids.append(pericope_id)
        start = pericope["start"]
        end = pericope["end"]
        selected = iter_range(start, end, source["verses"])
        chapters = {verse["chapter"] for verse in selected}
        if len(chapters) != 1:
            raise SegmentError(f"{pericope_id} crosses a chapter boundary")
        if len(selected) > 20:
            raise SegmentError(f"{pericope_id} has {len(selected)} verses")
        for verse in selected:
            key = verse_key(verse["chapter"], verse["verse"])
            if key in covered:
                raise SegmentError(f"overlap at {key}")
            covered.append(key)

    source_keys = [
        verse_key(verse["chapter"], verse["verse"]) for verse in source["verses"]
    ]
    if covered != source_keys:
        raise SegmentError("segmentation does not cover every source verse in order")
    return plan
