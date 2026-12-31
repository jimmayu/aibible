#!/usr/bin/env python3
"""Refuse writes to charter paths.

Crowd workflows may write data branches and issues. They may not write
charter files, and they may not set approved.
"""

from __future__ import annotations

CHARTER_PATHS = (
    "docs/TRANSLATION_SPEC.md",
    "PHILOSOPHY.md",
    "README.md",
    "MAINTAINERS.md",
    "AGENT_PROTOCOL.md",
    "data/glossary.json",
    "docs/LOCKED_TERMS.json",
    "docs/GOVERNANCE_DESIGN.md",
    "docs/governance_config.json",
    "docs/crowd_config.json",
    "docs/CHARTER.md",
    "CODEOWNERS",
    ".github/workflows/",
    "scripts/validate_crowd_critique.py",
    "scripts/crowd_scheduler.py",
    "scripts/crowd_draft.py",
    "scripts/audit_log.py",
    "scripts/verify_audit.py",
    "scripts/charter_guard.py",
)

ALLOWED_WRITE_PREFIXES = (
    "data/crowd-critiques/",
    "data/audit/",
)


class CharterError(ValueError):
    """A workflow attempted to write a charter path."""


def is_charter_path(path: str) -> bool:
    normalized = path.lstrip("./")
    for item in CHARTER_PATHS:
        if item.endswith("/"):
            if normalized.startswith(item):
                return True
        elif normalized == item:
            return True
    return False


def assert_workflow_write(path: str) -> None:
    normalized = path.lstrip("./")
    if is_charter_path(normalized):
        raise CharterError(f"workflow must not write charter path {normalized}")
    if not any(normalized.startswith(prefix) for prefix in ALLOWED_WRITE_PREFIXES):
        raise CharterError(f"workflow write is outside the data branches: {normalized}")
