"""Pinned provider settings for the Ephesians pilot runner."""

from __future__ import annotations

import os
from dataclasses import dataclass
from urllib.parse import urlparse

DEFAULT_BASE_URL = "https://api.ppq.ai/v1"
DEFAULT_DRAFT_MODEL = "anthropic/claude-opus-5.6"
DEFAULT_CRITIQUE_MODEL = "google/gemini-4-argon"
DEFAULT_PROVIDER = "ppq.ai"
DEFAULT_CAP_USD = 10.0
DEFAULT_MAX_RETRIES = 3
DEFAULT_TIMEOUT_S = 180
KEY_ENV = "PPQ_API_KEY"
ALLOWED_LIVE_HOSTS = {"api.ppq.ai"}
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}

# ppq.ai bills reasoning tokens as output, but its public docs do not say
# whether max_tokens includes those tokens. The request therefore sends
# max_tokens = visible JSON allowance + reasoning allowance. Worst-case cost
# uses that same sent max_tokens value.
DRAFT_VISIBLE_PER_VERSE = 400
CRITIQUE_VISIBLE_PER_VERSE = 320
DRAFT_VISIBLE_FLOOR = 2048
CRITIQUE_VISIBLE_FLOOR = 2048
DRAFT_REASONING_CEILING = 8192
CRITIQUE_REASONING_CEILING = 4096
MAX_REVISION_LOOPS = 2


def visible_token_ceiling(verse_count: int, per_verse: int, floor: int) -> int:
    return max(floor, verse_count * per_verse)


def request_max_tokens(visible: int, reasoning: int) -> int:
    return visible + reasoning


@dataclass(frozen=True)
class RunnerConfig:
    base_url: str
    provider: str
    draft_model: str
    critique_model: str
    cap_usd: float
    max_retries: int
    timeout_s: int
    allow_loopback: bool

    @property
    def host(self) -> str:
        return urlparse(self.base_url).hostname or ""

    @property
    def models_url(self) -> str:
        return self.base_url.rstrip("/") + "/models"

    @property
    def completions_url(self) -> str:
        return self.base_url.rstrip("/") + "/chat/completions"


def load_config(
    *,
    base_url: str | None = None,
    cap_usd: float | None = None,
    allow_loopback: bool = False,
) -> RunnerConfig:
    url = (base_url or os.environ.get("MABT_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    parsed = urlparse(url)
    host = parsed.hostname or ""
    if parsed.scheme not in {"http", "https"} or not host:
        raise ValueError("provider base URL must be an http or https URL with a host")
    loopback = host in LOOPBACK_HOSTS
    if loopback:
        if not allow_loopback and os.environ.get("MABT_ALLOW_LOOPBACK") != "1":
            raise ValueError("loopback provider hosts are allowed only in tests")
    elif host not in ALLOWED_LIVE_HOSTS:
        raise ValueError("provider host must be api.ppq.ai")
    elif parsed.scheme != "https":
        raise ValueError("live provider URL must use https")
    cap = DEFAULT_CAP_USD if cap_usd is None else float(cap_usd)
    if cap <= 0:
        raise ValueError("spend cap must be greater than zero")
    return RunnerConfig(
        base_url=url,
        provider=DEFAULT_PROVIDER if host in ALLOWED_LIVE_HOSTS else "loopback",
        draft_model=os.environ.get("MABT_DRAFT_MODEL") or DEFAULT_DRAFT_MODEL,
        critique_model=os.environ.get("MABT_CRITIQUE_MODEL") or DEFAULT_CRITIQUE_MODEL,
        cap_usd=cap,
        max_retries=int(os.environ.get("MABT_MAX_RETRIES") or DEFAULT_MAX_RETRIES),
        timeout_s=int(os.environ.get("MABT_TIMEOUT_S") or DEFAULT_TIMEOUT_S),
        allow_loopback=loopback,
    )


def read_api_key() -> str:
    key = os.environ.get(KEY_ENV, "")
    if not key.strip():
        raise ValueError(f"{KEY_ENV} is not set")
    return key
