"""Persisted spend ledger and hard cap checks."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from mabt.pricing import ModelPrice


class SpendCapError(RuntimeError):
    """The next request would exceed the spend cap."""


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


class SpendLedger:
    def __init__(self, path: Path, cap_usd: float):
        self.path = path
        self.cap_usd = float(cap_usd)
        self.spent_usd = 0.0
        self.entries: list[dict] = []
        if path.is_file():
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.spent_usd = float(payload.get("spent_usd") or 0)
            self.entries = list(payload.get("entries") or [])
            stored_cap = payload.get("cap_usd")
            if stored_cap is not None:
                self.cap_usd = min(self.cap_usd, float(stored_cap))

    def remaining(self) -> float:
        return self.cap_usd - self.spent_usd

    def worst_case(self, price: ModelPrice, input_tokens: int, output_tokens: int) -> float:
        return price.worst_case_usd(input_tokens, output_tokens)

    def assert_can_spend(self, worst_case_usd: float) -> None:
        projected = self.spent_usd + worst_case_usd
        if projected > self.cap_usd + 1e-12:
            raise SpendCapError(
                "spend cap would be exceeded: "
                f"spent ${self.spent_usd:.6f} plus worst-case "
                f"${worst_case_usd:.6f} is above cap ${self.cap_usd:.2f}"
            )

    def reserve(self, entry: dict) -> None:
        worst = float(entry["worst_case_usd"])
        self.assert_can_spend(worst)
        self.spent_usd += worst
        record = dict(entry)
        record["status"] = "reserved"
        record["recorded_at"] = utc_now()
        self.entries.append(record)
        self._write()

    def settle(self, actual_usd: float, usage: dict) -> None:
        if not self.entries or self.entries[-1].get("status") != "reserved":
            raise RuntimeError("no spend reservation to settle")
        reserved = float(self.entries[-1]["worst_case_usd"])
        charged = max(float(actual_usd), 0.0)
        self.spent_usd += charged - reserved
        if self.spent_usd < 0:
            self.spent_usd = 0.0
        self.entries[-1]["status"] = "settled"
        self.entries[-1]["actual_usd"] = charged
        self.entries[-1]["usage"] = usage
        self.entries[-1]["settled_at"] = utc_now()
        self._write()

    def keep_uncertain(self, reason: str) -> None:
        if not self.entries or self.entries[-1].get("status") != "reserved":
            return
        self.entries[-1]["status"] = "uncertain"
        self.entries[-1]["actual_usd"] = float(self.entries[-1]["worst_case_usd"])
        self.entries[-1]["reason"] = reason
        self.entries[-1]["settled_at"] = utc_now()
        self._write()

    def release_unbilled(self) -> None:
        if not self.entries or self.entries[-1].get("status") != "reserved":
            return
        reserved = float(self.entries[-1]["worst_case_usd"])
        self.spent_usd -= reserved
        if self.spent_usd < 0:
            self.spent_usd = 0.0
        self.entries[-1]["status"] = "unbilled"
        self.entries[-1]["actual_usd"] = 0.0
        self.entries[-1]["settled_at"] = utc_now()
        self._write()

    def _write(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": "1.0.0",
            "cap_usd": self.cap_usd,
            "spent_usd": round(self.spent_usd, 10),
            "entries": self.entries,
        }
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)
