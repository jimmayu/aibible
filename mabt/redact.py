"""Redact the operator API key from any text that might be printed or stored."""

from __future__ import annotations

from mabt.config import KEY_ENV


def redact(text: str, key: str | None) -> str:
    if not isinstance(text, str):
        text = str(text)
    if key:
        text = text.replace(key, "[redacted]")
    return text


def redact_exception(exc: BaseException, key: str | None) -> str:
    return redact(f"{type(exc).__name__}: {exc}", key)


def assert_no_key(text: str, key: str | None) -> None:
    if key and key in text:
        raise RuntimeError(f"{KEY_ENV} appeared in output that must stay redacted")
