"""Draft, critique, and revise one pericope, with dry-run as the default."""

from __future__ import annotations

import json
from pathlib import Path

from mabt.config import MAX_REVISION_LOOPS, RunnerConfig, load_config
from mabt.ingest import load_normalized
from mabt.paths import GLOSSARY_PATH, ROOT
from mabt.pricing import PriceError, load_prices
from mabt.prompts import (
    build_critique_prompt,
    build_packets,
    build_revision_prompt,
    revision_prompt_meta,
)
from mabt.provider import ProviderClient, ProviderError
from mabt.records import (
    apply_critique,
    apply_draft,
    book_path,
    critique_path,
    draft_provenance,
    ledger_path,
    load_json,
    pipeline_critique_ready,
    pipeline_draft_ready,
    failed_response_path,
    state_path,
    verse_index,
    write_json,
)
from mabt.segment import validate_segmentation
from mabt.spend import SpendCapError, SpendLedger
from mabt.tokens import TOKENIZER_ID, count_tokens
from mabt.validate_output import (
    OutputError,
    extract_json_object,
    glossary_warnings,
    validate_critique_output,
    validate_draft_output,
)


class RunnerError(RuntimeError):
    """The runner failed closed."""


def _packet_map(book_id: str) -> dict[str, dict]:
    source = load_normalized(book_id)
    return {packet["pericope_id"]: packet for packet in build_packets(book_id, source)}


def select_pericopes(
    book_id: str,
    pericope_id: str | None,
    remaining: bool,
    output_root: Path,
) -> list[str]:
    plan = validate_segmentation(book_id)
    ids = [item["pericope_id"] for item in plan["pericopes"]]
    if pericope_id and remaining:
        raise RunnerError("choose either --pericope or --remaining")
    if pericope_id:
        if pericope_id not in ids:
            raise RunnerError(f"unknown pericope {pericope_id}")
        return [pericope_id]
    if remaining:
        book = load_json(book_path(output_root, book_id))
        packets = _packet_map(book_id)
        pending = []
        by_key = verse_index(book)
        for item in plan["pericopes"]:
            packet = packets[item["pericope_id"]]
            verses = [
                by_key[(verse["chapter"], verse["verse"])]
                for verse in packet["source_verses"]
            ]
            done = critique_path(output_root, item["pericope_id"]).is_file() and all(
                verse.get("review", {}).get("status") == "ai_critiqued"
                and pipeline_critique_ready(
                    verse,
                    packet["critique_prompt_hash"],
                    verse.get("provenance", {}).get("critique_model") or "",
                )
                for verse in verses
            )
            if not done:
                pending.append(item["pericope_id"])
        return pending
    return ids


def _draft_from_book(book: dict, source_verses: list[dict]) -> list[dict]:
    by_key = verse_index(book)
    draft = []
    for source in source_verses:
        record = by_key[(source["chapter"], source["verse"])]
        rationale_map = (record.get("provenance") or {}).get("rationale_by_ref") or {}
        draft.append(
            {
                "ref": source["published_ref"],
                "draft_text": record["draft_text"],
                "italics": record["italics"],
                "footnotes": record["footnotes"],
                "rationale": rationale_map.get(source["published_ref"])
                or "Resumed from a saved pipeline draft.",
            }
        )
    return draft


def estimate_pericope_cost(packet: dict, prices: dict, config: RunnerConfig) -> dict:
    draft_price = prices[config.draft_model]
    critique_price = prices[config.critique_model]
    from mabt.prompts import conservative_draft_standin

    standin = conservative_draft_standin(packet["source_verses"])
    revision_prompt = build_revision_prompt(
        packet,
        standin,
        {
            "pericope_id": packet["pericope_id"],
            "needs_revision": True,
            "verses": [
                {
                    "ref": verse["published_ref"],
                    "findings": [
                        {
                            "category": "glossary",
                            "severity": "blocking",
                            "explanation": "x" * 240,
                            "proposed_rendering": "x" * 120,
                        }
                    ],
                }
                for verse in packet["source_verses"]
            ],
        },
        1,
    )
    revision_input = count_tokens(revision_prompt)
    draft_out = packet["draft_max_tokens"]
    critique_out = packet["critique_max_tokens"]
    draft_cost = draft_price.worst_case_usd(packet["draft_input_tokens"], draft_out)
    critique_cost = critique_price.worst_case_usd(
        packet["critique_input_tokens"], critique_out
    )
    revision_cost = draft_price.worst_case_usd(revision_input, draft_out)
    loops = MAX_REVISION_LOOPS
    total = draft_cost + critique_cost + loops * (revision_cost + critique_cost)
    return {
        "pericope_id": packet["pericope_id"],
        "verse_count": packet["verse_count"],
        "draft_input_tokens": packet["draft_input_tokens"],
        "critique_input_tokens": packet["critique_input_tokens"],
        "revision_input_tokens": revision_input,
        "draft_output_token_ceiling": draft_out,
        "critique_output_token_ceiling": critique_out,
        "draft_worst_case_usd": draft_cost,
        "critique_worst_case_usd": critique_cost,
        "revision_worst_case_usd": revision_cost,
        "trial_worst_case_usd": total,
        "revision_loops_assumed": loops,
    }


def dry_run_report(
    book_id: str,
    pericope_ids: list[str],
    config: RunnerConfig,
    catalog: dict | None = None,
) -> dict:
    packets = _packet_map(book_id)
    prices = None
    price_error = None
    try:
        prices = load_prices(config, catalog=catalog)
    except (PriceError, ValueError) as exc:
        price_error = str(exc)
    pericopes = []
    total = 0.0
    for pericope_id in pericope_ids:
        packet = packets[pericope_id]
        row = {
            "pericope_id": pericope_id,
            "verse_count": packet["verse_count"],
            "draft_input_tokens": packet["draft_input_tokens"],
            "critique_input_tokens": packet["critique_input_tokens"],
            "draft_max_tokens": packet["draft_max_tokens"],
            "critique_max_tokens": packet["critique_max_tokens"],
            "draft_output_token_ceiling": packet["draft_max_tokens"],
            "critique_output_token_ceiling": packet["critique_max_tokens"],
        }
        if prices:
            cost = estimate_pericope_cost(packet, prices, config)
            row.update(cost)
            total += cost["trial_worst_case_usd"]
        pericopes.append(row)
    report = {
        "book_id": book_id,
        "mode": "dry-run",
        "model_calls": 0,
        "tokenizer": TOKENIZER_ID,
        "provider": config.provider,
        "draft_model": config.draft_model,
        "critique_model": config.critique_model,
        "cap_usd": config.cap_usd,
        "prices_available": prices is not None,
        "price_error": price_error,
        "worst_case_usd": total if prices else None,
        "pericopes": pericopes,
    }
    if prices:
        report["prices"] = {
            model: {
                "input_per_1M_tokens": price.input_per_1m,
                "output_per_1M_tokens": price.output_per_1m,
                "reasoning_per_1M_tokens": price.reasoning_per_1m,
            }
            for model, price in prices.items()
        }
    return report


def format_dry_run(report: dict) -> str:
    lines = [
        f"book: {report['book_id']}",
        "mode: dry-run",
        "model_calls: 0",
        f"tokenizer: {report['tokenizer']}",
        f"provider: {report['provider']}",
        f"draft_model: {report['draft_model']}",
        f"critique_model: {report['critique_model']}",
        f"cap_usd: {report['cap_usd']:.2f}",
        f"prices_available: {str(report['prices_available']).lower()}",
    ]
    if report.get("price_error"):
        lines.append(f"price_error: {report['price_error']}")
    if report.get("worst_case_usd") is not None:
        lines.append(f"worst_case_usd: {report['worst_case_usd']:.6f}")
    for row in report["pericopes"]:
        lines.append(
            f"{row['pericope_id']}: verses={row['verse_count']} "
            f"draft_input={row['draft_input_tokens']} "
            f"critique_input={row['critique_input_tokens']}"
        )
        if "trial_worst_case_usd" in row:
            lines.append(
                f"{row['pericope_id']}_worst_case_usd: {row['trial_worst_case_usd']:.6f}"
            )
    return "\n".join(lines) + "\n"


def _accept_completion(result) -> dict:
    if result.finish_reason == "length":
        raise OutputError("model output was truncated")
    if result.finish_reason not in {None, "stop"}:
        raise OutputError(f"model stopped with finish_reason {result.finish_reason}")
    return extract_json_object(result.content)


def save_failed_response(
    output_root: Path,
    book_id: str,
    pericope_id: str,
    stage: str,
    result,
    reason: str,
    key: str,
) -> None:
    from mabt.redact import redact

    write_json(
        failed_response_path(output_root, book_id, pericope_id, stage),
        {
            "pericope_id": pericope_id,
            "stage": stage,
            "model": result.model,
            "finish_reason": result.finish_reason,
            "usage": result.usage,
            "failure_reason": reason,
            "content": redact(result.content, key),
        },
    )


def load_failed_response(output_root: Path, book_id: str, pericope_id: str, stage: str):
    path = failed_response_path(output_root, book_id, pericope_id, stage)
    if not path.is_file():
        return None
    return load_json(path)


class _SavedResult:
    def __init__(self, payload: dict):
        self.content = payload.get("content") or ""
        self.finish_reason = payload.get("finish_reason")
        self.model = payload.get("model") or ""
        self.usage = payload.get("usage") or {}


def run_live(
    book_id: str,
    pericope_ids: list[str],
    config: RunnerConfig,
    *,
    output_root: Path,
    catalog: dict | None = None,
    sleeper=None,
    api_key: str | None = None,
) -> dict:
    from mabt.config import read_api_key

    key = api_key if api_key is not None else read_api_key()
    prices = load_prices(config, catalog=catalog)
    ledger = SpendLedger(ledger_path(output_root), config.cap_usd)
    client = ProviderClient(
        config, ledger, prices, sleeper=sleeper, api_key=key
    )
    glossary = load_json(GLOSSARY_PATH)
    packets = _packet_map(book_id)
    book = load_json(book_path(output_root, book_id))
    revision_version, revision_hash = revision_prompt_meta()
    draft_model_id = config.draft_model
    completed = []
    for pericope_id in pericope_ids:
        packet = packets[pericope_id]
        source_verses = packet["source_verses"]
        by_key = verse_index(book)
        current = [
            by_key[(verse["chapter"], verse["verse"])] for verse in source_verses
        ]
        if all(
            pipeline_critique_ready(
                verse, packet["critique_prompt_hash"], config.critique_model
            )
            for verse in current
        ) and critique_path(output_root, pericope_id).is_file():
            completed.append({"pericope_id": pericope_id, "resumed": True})
            continue

        draft_verses = None
        if all(
            pipeline_draft_ready(
                verse,
                packet["draft_prompt_hash"],
                verse.get("provenance", {}).get("model") or "",
                revision_hash,
            )
            and (verse.get("provenance") or {}).get("provider") == config.provider
            for verse in current
        ):
            draft_verses = _draft_from_book(book, source_verses)
            validate_draft_output(
                {"pericope_id": pericope_id, "verses": draft_verses},
                pericope_id,
                source_verses,
                glossary,
            )
        else:
            saved = load_failed_response(output_root, book_id, pericope_id, "draft")
            result = None
            if saved:
                try:
                    payload = _accept_completion(_SavedResult(saved))
                    draft_verses = validate_draft_output(
                        payload, pericope_id, source_verses, glossary
                    )
                    result = _SavedResult(saved)
                except OutputError:
                    draft_verses = None
            if draft_verses is None:
                result = client.complete(
                    model=config.draft_model,
                    prompt=packet["draft_prompt"],
                    max_tokens=packet["draft_max_tokens"],
                    reasoning_ceiling=packet["draft_reasoning_ceiling"],
                    input_tokens=packet["draft_input_tokens"],
                    stage="draft",
                    pericope_id=pericope_id,
                )
                try:
                    payload = _accept_completion(result)
                    draft_verses = validate_draft_output(
                        payload, pericope_id, source_verses, glossary
                    )
                except OutputError as exc:
                    save_failed_response(
                        output_root,
                        book_id,
                        pericope_id,
                        "draft",
                        result,
                        str(exc),
                        key,
                    )
                    raise
            usage = dict(result.usage)
            cost = prices[config.draft_model].actual_usd(
                usage["input_tokens"],
                usage["output_tokens"],
                usage["reasoning_tokens"],
            ) if usage.get("reported") else 0
            provenance = draft_provenance(
                provider=config.provider,
                model=config.draft_model,
                prompt_version=packet["draft_prompt_version"],
                prompt_hash=packet["draft_prompt_hash"],
                usage=usage,
                cost_usd=cost,
            )
            provenance["rationale_by_ref"] = {
                item["ref"]: item["rationale"] for item in draft_verses
            }
            provenance["glossary_warnings"] = glossary_warnings(
                draft_verses, source_verses, glossary
            )
            apply_draft(book, source_verses, draft_verses, provenance, pericope_id)
            write_json(book_path(output_root, book_id), book)

        critique = None
        loops_done = 0
        state_file = state_path(output_root, book_id, pericope_id)
        if state_file.is_file():
            saved = load_json(state_file)
            loops_done = int(saved.get("revision_loops") or 0)
            if saved.get("critique") and saved.get("draft_prompt_hash") == packet["draft_prompt_hash"]:
                critique = saved["critique"]

        while True:
            if critique is None:
                critique_prompt = build_critique_prompt(packet, draft_verses)
                saved = load_failed_response(
                    output_root, book_id, pericope_id, "critique"
                )
                critique = None
                if saved:
                    try:
                        payload = _accept_completion(_SavedResult(saved))
                        critique = validate_critique_output(
                            payload, pericope_id, source_verses
                        )
                    except OutputError:
                        critique = None
                if critique is None:
                    result = client.complete(
                        model=config.critique_model,
                        prompt=critique_prompt,
                        max_tokens=packet["critique_max_tokens"],
                        reasoning_ceiling=packet["critique_reasoning_ceiling"],
                        input_tokens=count_tokens(critique_prompt),
                        stage="critique",
                        pericope_id=pericope_id,
                    )
                    try:
                        payload = _accept_completion(result)
                        critique = validate_critique_output(
                            payload, pericope_id, source_verses
                        )
                    except OutputError as exc:
                        save_failed_response(
                            output_root,
                            book_id,
                            pericope_id,
                            "critique",
                            result,
                            str(exc),
                            key,
                        )
                        raise
                write_json(
                    state_file,
                    {
                        "pericope_id": pericope_id,
                        "draft_prompt_hash": packet["draft_prompt_hash"],
                        "critique": critique,
                        "revision_loops": loops_done,
                    },
                )
            if not critique["needs_revision"] or loops_done >= MAX_REVISION_LOOPS:
                break
            loops_done += 1
            revision_prompt = build_revision_prompt(
                packet, draft_verses, critique, loops_done
            )
            result = client.complete(
                model=config.draft_model,
                prompt=revision_prompt,
                max_tokens=packet["draft_max_tokens"],
                reasoning_ceiling=packet["draft_reasoning_ceiling"],
                input_tokens=count_tokens(revision_prompt),
                stage="revision",
                pericope_id=pericope_id,
            )
            try:
                payload = _accept_completion(result)
                draft_verses = validate_draft_output(
                    payload, pericope_id, source_verses, glossary
                )
            except OutputError as exc:
                save_failed_response(
                    output_root,
                    book_id,
                    pericope_id,
                    "revision",
                    result,
                    str(exc),
                    key,
                )
                raise
            usage = dict(result.usage)
            cost = prices[config.draft_model].actual_usd(
                usage["input_tokens"],
                usage["output_tokens"],
                usage["reasoning_tokens"],
            ) if usage.get("reported") else ledger.entries[-1]["worst_case_usd"]
            provenance = draft_provenance(
                provider=config.provider,
                model=config.draft_model,
                prompt_version=revision_version,
                prompt_hash=revision_hash,
                usage=usage,
                cost_usd=cost,
            )
            provenance["rationale_by_ref"] = {
                item["ref"]: item["rationale"] for item in draft_verses
            }
            provenance["glossary_warnings"] = glossary_warnings(
                draft_verses, source_verses, glossary
            )
            apply_draft(book, source_verses, draft_verses, provenance, pericope_id)
            write_json(book_path(output_root, book_id), book)
            critique = None

        critique_usage = ledger.entries[-1].get("usage") or {}
        critique_cost = ledger.entries[-1].get("actual_usd") or 0
        artifact = {
            "schema_version": "1.0.0",
            "pericope_id": pericope_id,
            "provider": config.provider,
            "model": config.critique_model,
            "prompt_version": packet["critique_prompt_version"],
            "prompt_hash": packet["critique_prompt_hash"],
            "same_model": config.draft_model == config.critique_model,
            "needs_revision": critique["needs_revision"],
            "revision_loops": loops_done,
            "token_usage": critique_usage,
            "cost_usd": critique_cost,
            "verses": critique["verses"],
        }
        write_json(critique_path(output_root, pericope_id), artifact)
        apply_critique(
            book,
            source_verses,
            {
                "critique_model": config.critique_model,
                "critique_prompt_version": packet["critique_prompt_version"],
                "critique_prompt_hash": packet["critique_prompt_hash"],
                "critique_token_usage": critique_usage,
                "critique_cost_usd": critique_cost,
            },
        )
        write_json(book_path(output_root, book_id), book)
        completed.append(
            {
                "pericope_id": pericope_id,
                "status": "ai_critiqued",
                "revision_loops": loops_done,
                "needs_revision": critique["needs_revision"],
            }
        )
    return {
        "book_id": book_id,
        "mode": "live",
        "spent_usd": ledger.spent_usd,
        "cap_usd": ledger.cap_usd,
        "pericopes": completed,
    }


def run_command(args) -> int:
    output_root = Path(args.root) if getattr(args, "root", None) else ROOT
    allow_loopback = bool(getattr(args, "allow_loopback", False))
    config = load_config(
        base_url=getattr(args, "base_url", None),
        cap_usd=getattr(args, "cap", None),
        allow_loopback=allow_loopback,
    )
    live = bool(args.allow_paid) and not bool(args.dry_run)
    pericope_ids = select_pericopes(
        args.book,
        getattr(args, "pericope", None),
        bool(getattr(args, "remaining", False)),
        output_root,
    )
    if not live:
        catalog = None
        price_file = getattr(args, "price_file", None)
        if price_file:
            catalog = json.loads(Path(price_file).read_text(encoding="utf-8"))
        report = dry_run_report(args.book, pericope_ids, config, catalog=catalog)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(format_dry_run(report), end="")
        return 0
    try:
        result = run_live(
            args.book,
            pericope_ids,
            config,
            output_root=output_root,
        )
    except (PriceError, SpendCapError, ProviderError, OutputError, RunnerError, ValueError) as exc:
        import os
        import sys

        from mabt.redact import redact

        message = redact(str(exc), os.environ.get("PPQ_API_KEY"))
        print(f"error: {message}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0
