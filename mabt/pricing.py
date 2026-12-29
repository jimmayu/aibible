"""Load public model prices. Refuse a run when a price cannot be determined."""

from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request

from mabt.config import RunnerConfig
from mabt.http_client import RedirectRefused, urlopen_no_redirect


class PriceError(ValueError):
    """A required model price is missing or unusable."""


@dataclass(frozen=True)
class ModelPrice:
    model_id: str
    input_per_1m: float
    output_per_1m: float
    reasoning_per_1m: float
    supported_parameters: tuple[str, ...]

    def worst_case_usd(self, input_tokens: int, output_tokens: int) -> float:
        output_rate = max(self.output_per_1m, self.reasoning_per_1m)
        return (input_tokens / 1_000_000) * self.input_per_1m + (
            output_tokens / 1_000_000
        ) * output_rate

    def actual_usd(
        self,
        input_tokens: int,
        output_tokens: int,
        reasoning_tokens: int,
    ) -> float:
        return (
            (input_tokens / 1_000_000) * self.input_per_1m
            + (output_tokens / 1_000_000) * self.output_per_1m
            + (reasoning_tokens / 1_000_000) * self.reasoning_per_1m
        )


def _as_float(value, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PriceError(f"{label} is missing")
    number = float(value)
    if number < 0:
        raise PriceError(f"{label} is negative")
    return number


def parse_model_price(entry: dict, model_id: str) -> ModelPrice:
    if not isinstance(entry, dict):
        raise PriceError(f"price entry for {model_id} is not an object")
    pricing = entry.get("pricing")
    if not isinstance(pricing, dict):
        raise PriceError(f"price for {model_id} cannot be determined")
    if pricing.get("type") not in {None, "per_token"}:
        raise PriceError(f"price type for {model_id} is not per_token")
    if pricing.get("currency") not in {None, "USD"}:
        raise PriceError(f"price currency for {model_id} is not USD")
    params = entry.get("supported_parameters") or []
    if not isinstance(params, list) or not all(isinstance(item, str) for item in params):
        params = []
    reasoning = pricing.get("reasoning_per_1M_tokens")
    output = _as_float(pricing.get("output_per_1M_tokens"), f"{model_id} output price")
    if reasoning is None:
        reasoning_rate = output
    else:
        reasoning_rate = _as_float(reasoning, f"{model_id} reasoning price")
    return ModelPrice(
        model_id=model_id,
        input_per_1m=_as_float(
            pricing.get("input_per_1M_tokens"), f"{model_id} input price"
        ),
        output_per_1m=output,
        reasoning_per_1m=reasoning_rate,
        supported_parameters=tuple(params),
    )


def prices_from_catalog(catalog: dict, model_ids: list[str]) -> dict[str, ModelPrice]:
    rows = catalog.get("data") if isinstance(catalog, dict) else None
    if not isinstance(rows, list):
        raise PriceError("model catalog is missing a data array")
    by_id = {}
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("id"), str):
            by_id[row["id"]] = row
            for alias in row.get("aliases") or []:
                if isinstance(alias, str):
                    by_id.setdefault(alias, row)
    found = {}
    for model_id in model_ids:
        entry = by_id.get(model_id)
        if entry is None:
            raise PriceError(f"price for {model_id} cannot be determined")
        found[model_id] = parse_model_price(entry, model_id)
    return found


def fetch_catalog(config: RunnerConfig, timeout_s: int | None = None) -> dict:
    request = Request(
        config.models_url,
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with urlopen_no_redirect(request, timeout=timeout_s or config.timeout_s) as resp:
            raw = resp.read()
    except HTTPError as exc:
        raise PriceError(f"model catalog request failed with HTTP {exc.code}") from None
    except URLError:
        raise PriceError("model catalog request failed") from None
    except RedirectRefused:
        raise PriceError("model catalog redirect was refused") from None
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise PriceError("model catalog was not valid JSON") from None
    if not isinstance(payload, dict):
        raise PriceError("model catalog was not an object")
    return payload


def load_prices(
    config: RunnerConfig,
    catalog: dict | None = None,
) -> dict[str, ModelPrice]:
    payload = catalog if catalog is not None else fetch_catalog(config)
    return prices_from_catalog(payload, [config.draft_model, config.critique_model])
