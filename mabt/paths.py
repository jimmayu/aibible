"""Repository paths used by the pipeline."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BYZANTINE = ROOT / "data" / "source" / "source-texts" / "byzantine-majority-text"
ACCENTED_CSV = BYZANTINE / "csv-unicode" / "ccat" / "no-variants"
STRONGS_CSV = BYZANTINE / "csv-unicode" / "strongs" / "with-parsing"
NORMALIZED_DIR = ROOT / "data" / "source" / "normalized"
PERICOPE_DIR = ROOT / "data" / "pericopes"
PROMPTS_DIR = ROOT / "prompts"
GLOSSARY_PATH = ROOT / "data" / "glossary.json"
SPEC_PATH = ROOT / "docs" / "TRANSLATION_SPEC.md"
PINNED_BYZANTINE_COMMIT = "27a45ff1b7be6c17ccbfeac414f3f55732ae8e28"
SOURCE_EDITION = "Robinson-Pierpont Byzantine Majority Text (2018)"

BOOKS = {
    "ephesians": {
        "book_id": "ephesians",
        "book_name": "Ephesians",
        "csv_stem": "EPH",
        "testament": "NT",
    },
    "philippians": {
        "book_id": "philippians",
        "book_name": "Philippians",
        "csv_stem": "PHP",
        "testament": "NT",
    },
}
