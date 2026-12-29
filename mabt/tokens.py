"""Declared token counter for dry-run estimates and spend reservations."""

from __future__ import annotations

TOKENIZER_ID = "utf8_bytes"


def count_tokens(text: str) -> int:
    """Upper bound on input tokens: one token per UTF-8 byte.

    Greek prompts tokenize more densely than one token per three characters.
    A byte-level bound stays at or above the billed input count.
    """
    if not text:
        return 0
    return len(text.encode("utf-8"))
