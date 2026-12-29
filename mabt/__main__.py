"""CLI for ingest, segmentation checks, issue dry-run, and the M4 runner."""

from __future__ import annotations

import argparse
import json
import sys

from mabt.dry_run import estimate, format_report
from mabt.ingest import IngestError, ingest_book, write_normalized
from mabt.issues import format_issue_plan
from mabt.runner import RunnerError, run_command
from mabt.segment import SegmentError, validate_segmentation


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mabt")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="Write normalized source tokens")
    ingest.add_argument("--book", required=True)

    segment = sub.add_parser("segment", help="Check a pericope segmentation file")
    segment.add_argument("--book", required=True)
    segment.add_argument("--check", action="store_true", required=True)

    issues = sub.add_parser("issues", help="Print the pericope issue plan")
    issues.add_argument("--book", required=True)
    issues.add_argument("--dry-run", action="store_true", required=True)

    run = sub.add_parser(
        "run",
        help="Dry-run by default. Live draft, critique, and revision need --allow-paid.",
    )
    run.add_argument("--book", required=True)
    run.add_argument("--stage", default="all", choices=["draft", "critique", "all"])
    run.add_argument("--pericope", help="One pericope id, for example ephesians.p01")
    run.add_argument(
        "--remaining",
        action="store_true",
        help="Run pericopes that are not yet ai_critiqued",
    )
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--allow-paid", action="store_true")
    run.add_argument("--json", action="store_true")
    run.add_argument("--cap", type=float, default=None, help="Spend cap in USD")
    run.add_argument("--base-url", default=None)
    run.add_argument("--price-file", default=None)
    run.add_argument("--root", default=None, help=argparse.SUPPRESS)
    run.add_argument("--allow-loopback", action="store_true", help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "ingest":
            payload = ingest_book(args.book)
            path = write_normalized(args.book, payload)
            print(
                f"wrote {path} ({payload['verse_count']} verses, "
                f"{payload['word_count']} words)"
            )
            return 0
        if args.command == "segment":
            plan = validate_segmentation(args.book)
            print(f"ok {args.book} ({len(plan['pericopes'])} pericopes)")
            return 0
        if args.command == "issues":
            sys.stdout.write(format_issue_plan(args.book))
            return 0
        if args.command == "run":
            return run_command(args)
    except (IngestError, SegmentError, RunnerError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
