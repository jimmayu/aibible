"""Deterministic Greek ingest from the pinned Byzantine submodule."""

from __future__ import annotations

import csv
import json
import re
import subprocess
from pathlib import Path

from mabt.paths import (
    ACCENTED_CSV,
    BOOKS,
    BYZANTINE,
    NORMALIZED_DIR,
    PINNED_BYZANTINE_COMMIT,
    ROOT,
    SOURCE_EDITION,
    STRONGS_CSV,
)

STRONGS_TOKEN = re.compile(r"(\S+)\s+(\d+)\s+\{([^}]+)\}")
EDGE_PUNCT = "¶,.;·-\"“”‘()[]{}"


class IngestError(ValueError):
    """Raised when source files cannot be joined safely."""


def current_byzantine_commit() -> str:
    """Return the pinned gitlink, even when the submodule is not checked out."""
    gitlink = subprocess.run(
        [
            "git",
            "rev-parse",
            "HEAD:data/source/source-texts/byzantine-majority-text",
        ],
        check=False,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    if gitlink.returncode == 0 and gitlink.stdout.strip():
        return gitlink.stdout.strip()
    if not (BYZANTINE / ".git").exists() and not (BYZANTINE / "README.md").is_file():
        raise IngestError("Byzantine submodule is not available")
    result = subprocess.run(
        ["git", "-C", str(BYZANTINE), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    commit = result.stdout.strip()
    parent = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    if commit == parent.stdout.strip():
        raise IngestError("Byzantine submodule is not checked out")
    return commit


def assert_pinned_submodule() -> str:
    commit = current_byzantine_commit()
    if commit != PINNED_BYZANTINE_COMMIT:
        raise IngestError(
            f"Byzantine submodule is {commit}, expected {PINNED_BYZANTINE_COMMIT}"
        )
    return commit


def accented_words(text: str) -> list[str]:
    words = []
    for raw in text.replace("¶", " ").split():
        surface = raw.strip(EDGE_PUNCT)
        if surface:
            words.append(surface)
    return words


def parse_strongs_tokens(text: str) -> list[dict[str, str]]:
    tokens = []
    consumed = []
    for match in STRONGS_TOKEN.finditer(text):
        tokens.append(
            {
                "lemma_hint": match.group(1),
                "strong": match.group(2),
                "morph": match.group(3),
            }
        )
        consumed.append(match.group(0))
    leftover = STRONGS_TOKEN.sub("", text).strip()
    if leftover:
        raise IngestError(f"unparsed Strong's text: {leftover}")
    if not tokens:
        raise IngestError("Strong's verse has no tokens")
    return tokens


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise IngestError(f"empty CSV: {path}")
    return rows


def ingest_book(book_id: str) -> dict:
    if book_id not in BOOKS:
        raise IngestError(f"unsupported book: {book_id}")
    meta = BOOKS[book_id]
    commit = assert_pinned_submodule()
    accented_path = ACCENTED_CSV / f"{meta['csv_stem']}.csv"
    strongs_path = STRONGS_CSV / f"{meta['csv_stem']}.csv"
    accented_rows = read_csv(accented_path)
    strongs_rows = read_csv(strongs_path)
    if len(accented_rows) != len(strongs_rows):
        raise IngestError("accented and Strong's verse counts differ")

    verses = []
    word_count = 0
    for accented, strongs in zip(accented_rows, strongs_rows):
        chapter = int(accented["chapter"])
        verse = int(accented["verse"])
        if chapter != int(strongs["chapter"]) or verse != int(strongs["verse"]):
            raise IngestError(f"verse mismatch at {chapter}:{verse}")
        surfaces = accented_words(accented["text"])
        parsed = parse_strongs_tokens(strongs["text"])
        if len(surfaces) != len(parsed):
            raise IngestError(
                f"{meta['book_name']} {chapter}:{verse} has {len(surfaces)} "
                f"accented words and {len(parsed)} Strong's tokens"
            )
        tokens = []
        for index, (surface, morph) in enumerate(zip(surfaces, parsed), start=1):
            tokens.append(
                {
                    "i": index,
                    "surface": surface,
                    "lemma_hint": morph["lemma_hint"],
                    "strong": morph["strong"],
                    "morph": morph["morph"],
                }
            )
        word_count += len(tokens)
        ref = f"{meta['book_name']} {chapter}:{verse}"
        verses.append(
            {
                "book_id": book_id,
                "source_edition": SOURCE_EDITION,
                "source_ref": ref,
                "published_ref": ref,
                "chapter": chapter,
                "verse": verse,
                "tokens": tokens,
            }
        )

    return {
        "schema_version": "1.0.0",
        "book_id": book_id,
        "book_name": meta["book_name"],
        "testament": meta["testament"],
        "source_edition": SOURCE_EDITION,
        "source_commit": commit,
        "verse_count": len(verses),
        "word_count": word_count,
        "verses": verses,
    }


def write_normalized(book_id: str, payload: dict | None = None) -> Path:
    data = payload if payload is not None else ingest_book(book_id)
    NORMALIZED_DIR.mkdir(parents=True, exist_ok=True)
    path = NORMALIZED_DIR / f"{book_id}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def load_normalized(book_id: str) -> dict:
    path = NORMALIZED_DIR / f"{book_id}.json"
    if not path.is_file():
        raise IngestError(f"missing normalized file: {path}")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)
