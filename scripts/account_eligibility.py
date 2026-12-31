#!/usr/bin/env python3
"""Account-age and public-activity checks for non-trusted crowd accounts."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


def account_may_count(user: dict, governance: dict, trusted: bool, now: datetime | None = None) -> bool:
    """Return True when a non-trusted account is old enough and publicly active.

    Trusted accounts skip this check. The result decides whether work counts
    toward automatic selection. It is not a finding about the text.
    """
    if trusted:
        return True
    now = now or datetime.now(timezone.utc)
    created = user.get("created_at") or ""
    if not created:
        return False
    created_at = datetime.fromisoformat(created.replace("Z", "+00:00"))
    min_age = int(governance.get("account_min_age_days") or 30)
    if created_at > now - timedelta(days=min_age):
        return False
    if governance.get("require_public_activity"):
        public_repos = int(user.get("public_repos") or 0)
        public_gists = int(user.get("public_gists") or 0)
        if public_repos + public_gists <= 0:
            return False
    return True
