"""Declared token counter for dry-run estimates."""

from __future__ import annotations

TOKENIZER_ID = "chars_div_3_ceil"


def count_tokens(text: str) -> int:
    """Conservative heuristic: one token per three Unicode characters."""
    if not text:
        return 0
    return (len(text) + 2) // 3
