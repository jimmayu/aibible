"""Small shared constants that must stay aligned with repository checks."""

from __future__ import annotations

COPYRIGHT_MARKERS = (
    "esv",
    "niv",
    "nasb",
    "csb",
    "nlt",
    "net bible",
    "nrsv",
    "na28",
    "ubs5",
    "ubs4",
    "bhs",
    "bhq",
)


def copyright_markers() -> tuple[str, ...]:
    return COPYRIGHT_MARKERS
