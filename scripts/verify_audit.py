#!/usr/bin/env python3
"""Verify the published audit hash chain.

Usage:
  python3 scripts/verify_audit.py
  python3 scripts/verify_audit.py --log data/audit/log.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from audit_log import AuditError, load_events, verify_events  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path, default=ROOT / "data" / "audit" / "log.jsonl")
    args = parser.parse_args(argv)
    try:
        report = verify_events(load_events(args.log))
    except AuditError as exc:
        print(f"audit verification failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
