"""OpenAI-compatible client that talks only to the configured provider host."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request

from mabt.config import RunnerConfig, read_api_key
from mabt.http_client import RedirectRefused, urlopen_no_redirect
from mabt.pricing import ModelPrice
from mabt.redact import redact
from mabt.spend import SpendLedger


class ProviderError(RuntimeError):
    """A provider call failed."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


@dataclass
class CompletionResult:
    content: str
    finish_reason: str | None
    model: str
    usage: dict
    raw_status: int


def _host_allowed(url: str, config: RunnerConfig) -> bool:
    host = urlparse(url).hostname or ""
    return host == config.host


def _parse_usage(payload: dict) -> dict:
    usage = payload.get("usage") if isinstance(payload, dict) else None
    if not isinstance(usage, dict):
        return {
            "input_tokens": 0,
            "output_tokens": 0,
            "reasoning_tokens": 0,
            "reported": False,
        }
    input_tokens = usage.get("prompt_tokens", usage.get("input_tokens", 0)) or 0
    output_tokens = usage.get("completion_tokens", usage.get("output_tokens", 0)) or 0
    reasoning = 0
    details = usage.get("completion_tokens_details")
    if isinstance(details, dict):
        reasoning = details.get("reasoning_tokens") or 0
    reasoning = usage.get("reasoning_tokens", reasoning) or 0
    return {
        "input_tokens": int(input_tokens),
        "output_tokens": int(output_tokens),
        "reasoning_tokens": int(reasoning),
        "reported": True,
    }


def _message_content(payload: dict) -> tuple[str, str | None, str]:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ProviderError("provider response has no choices")
    choice = choices[0]
    if not isinstance(choice, dict):
        raise ProviderError("provider choice is not an object")
    message = choice.get("message") or {}
    content = message.get("content")
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") in {None, "text"}:
                parts.append(str(item.get("text") or ""))
            elif isinstance(item, str):
                parts.append(item)
        content = "".join(parts)
    if content is None:
        content = ""
    if not isinstance(content, str):
        raise ProviderError("provider content is not text")
    finish = choice.get("finish_reason")
    model = payload.get("model") if isinstance(payload.get("model"), str) else ""
    return content, finish if isinstance(finish, str) else None, model


def _error_message(status: int, body: str, key: str) -> str:
    snippet = redact(body[:500], key).replace("\n", " ")
    if status == 402:
        return f"provider returned HTTP 402 Payment Required: {snippet}"
    if status == 429:
        return f"provider returned HTTP 429 Too Many Requests: {snippet}"
    return f"provider returned HTTP {status}: {snippet}"


class ProviderClient:
    def __init__(
        self,
        config: RunnerConfig,
        ledger: SpendLedger,
        prices: dict[str, ModelPrice],
        *,
        sleeper: Callable[[float], None] | None = None,
        api_key: str | None = None,
    ):
        self.config = config
        self.ledger = ledger
        self.prices = prices
        self.sleeper = sleeper or time.sleep
        self._key = api_key if api_key is not None else read_api_key()

    def complete(
        self,
        *,
        model: str,
        prompt: str,
        max_tokens: int,
        reasoning_ceiling: int,
        input_tokens: int,
        stage: str,
        pericope_id: str,
    ) -> CompletionResult:
        price = self.prices.get(model)
        if price is None:
            raise ProviderError(f"price for {model} cannot be determined")
        # max_tokens already includes the reasoning allowance. Cost the sent cap.
        billed_output = max_tokens
        worst = self.ledger.worst_case(price, input_tokens, billed_output)
        attempt = 0
        while True:
            attempt += 1
            self.ledger.assert_can_spend(worst)
            self.ledger.reserve(
                {
                    "stage": stage,
                    "pericope_id": pericope_id,
                    "model": model,
                    "input_tokens_estimate": input_tokens,
                    "max_output_tokens": billed_output,
                    "worst_case_usd": worst,
                    "attempt": attempt,
                }
            )
            try:
                result = self._post(model, prompt, max_tokens, price)
            except ProviderError as exc:
                if exc.status in {402, 401, 403, 404}:
                    self.ledger.release_unbilled()
                    raise
                if exc.status == 429:
                    self.ledger.release_unbilled()
                    if attempt > self.config.max_retries:
                        raise
                    delay = getattr(exc, "retry_after", None)
                    if delay is None:
                        delay = min(2 ** (attempt - 1), 8)
                    self.sleeper(float(delay))
                    continue
                if exc.status is not None and exc.status >= 500:
                    self.ledger.keep_uncertain(f"HTTP {exc.status}")
                    if attempt > self.config.max_retries:
                        raise
                    delay = getattr(exc, "retry_after", None)
                    if delay is None:
                        delay = min(2 ** (attempt - 1), 8)
                    self.sleeper(float(delay))
                    continue
                # Unknown outcome: keep the worst-case reservation.
                raise
            except Exception:
                raise
            usage = result.usage
            if usage.get("reported"):
                actual = price.actual_usd(
                    usage["input_tokens"],
                    usage["output_tokens"],
                    usage["reasoning_tokens"],
                )
            else:
                actual = worst
            self.ledger.settle(actual, usage)
            return result

    def _post(
        self,
        model: str,
        prompt: str,
        max_tokens: int,
        price: ModelPrice,
    ) -> CompletionResult:
        if not _host_allowed(self.config.completions_url, self.config):
            raise ProviderError("refusing to send the API key to a host other than the configured provider")
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
        }
        params = set(price.supported_parameters)
        if "temperature" in params:
            body["temperature"] = 0
        if "top_p" in params:
            body["top_p"] = 1
        if "seed" in params:
            body["seed"] = 1
        if "reasoning_effort" in params:
            body["reasoning_effort"] = "low"
        if "response_format" in params:
            body["response_format"] = {"type": "json_object"}
        data = json.dumps(body).encode("utf-8")
        request = Request(
            self.config.completions_url,
            data=data,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": f"Bearer {self._key}",
            },
        )
        try:
            with urlopen_no_redirect(request, timeout=self.config.timeout_s) as resp:
                raw = resp.read()
                status = getattr(resp, "status", 200)
        except HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="replace")
            except Exception:
                err_body = ""
            error = ProviderError(_error_message(exc.code, err_body, self._key), status=exc.code)
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            if retry_after:
                try:
                    error.retry_after = float(retry_after)
                except ValueError:
                    error.retry_after = None
            raise error from None
        except URLError as exc:
            raise ProviderError(redact(f"provider request failed: {exc.reason}", self._key)) from None
        except RedirectRefused as exc:
            raise ProviderError(str(exc)) from None
        except ProviderError:
            raise
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ProviderError("provider response was not valid JSON") from None
        if not isinstance(payload, dict):
            raise ProviderError("provider response was not an object")
        content, finish, returned_model = _message_content(payload)
        return CompletionResult(
            content=content,
            finish_reason=finish,
            model=returned_model or model,
            usage=_parse_usage(payload),
            raw_status=status,
        )

    def redacted(self, text: str) -> str:
        return redact(text, self._key)
