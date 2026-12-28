"""Offline token estimator. Never calls a model or a paid API."""

from __future__ import annotations

from mabt.ingest import load_normalized
from mabt.prompts import build_packets
from mabt.segment import validate_segmentation
from mabt.tokens import TOKENIZER_ID


def estimate(book_id: str, stage: str = "all") -> dict:
    if stage not in {"draft", "critique", "all"}:
        raise ValueError(f"unsupported stage: {stage}")
    validate_segmentation(book_id)
    source = load_normalized(book_id)
    packets = build_packets(book_id, source)
    draft_input = sum(packet["draft_input_tokens"] for packet in packets)
    critique_input = sum(packet["critique_input_tokens"] for packet in packets)
    draft_output = sum(packet["draft_output_token_ceiling"] for packet in packets)
    critique_output = sum(packet["critique_output_token_ceiling"] for packet in packets)
    revision_count = (len(packets) + 1) // 2
    revision_input = 0
    revision_output = 0
    for packet in packets[:revision_count]:
        revision_input += packet["draft_input_tokens"] + packet["critique_input_tokens"]
        revision_output += (
            packet["draft_output_token_ceiling"] + packet["critique_output_token_ceiling"]
        )

    report = {
        "book_id": book_id,
        "stage": stage,
        "tokenizer": TOKENIZER_ID,
        "cache_hits": 0,
        "model_calls": 0,
        "pericope_count": len(packets),
        "verse_count": source["verse_count"],
        "word_count": source["word_count"],
        "draft_calls": len(packets) if stage in {"draft", "all"} else 0,
        "critique_calls": len(packets) if stage in {"critique", "all"} else 0,
        "draft_input_tokens": draft_input if stage in {"draft", "all"} else 0,
        "draft_output_token_ceiling": draft_output if stage in {"draft", "all"} else 0,
        "critique_input_tokens": critique_input if stage in {"critique", "all"} else 0,
        "critique_output_token_ceiling": (
            critique_output if stage in {"critique", "all"} else 0
        ),
        "revision_pericopes": revision_count if stage == "all" else 0,
        "revision_input_tokens": revision_input if stage == "all" else 0,
        "revision_output_token_ceiling": revision_output if stage == "all" else 0,
    }
    report["total_input_tokens"] = (
        report["draft_input_tokens"]
        + report["critique_input_tokens"]
        + report["revision_input_tokens"]
    )
    report["total_output_token_ceiling"] = (
        report["draft_output_token_ceiling"]
        + report["critique_output_token_ceiling"]
        + report["revision_output_token_ceiling"]
    )
    report["packets"] = [
        {
            "pericope_id": packet["pericope_id"],
            "verse_count": packet["verse_count"],
            "draft_input_tokens": packet["draft_input_tokens"],
            "critique_input_tokens": packet["critique_input_tokens"],
            "draft_output_token_ceiling": packet["draft_output_token_ceiling"],
            "critique_output_token_ceiling": packet["critique_output_token_ceiling"],
            "draft_prompt_version": packet["draft_prompt_version"],
            "critique_prompt_version": packet["critique_prompt_version"],
        }
        for packet in packets
    ]
    return report


def format_report(report: dict) -> str:
    lines = [
        f"book: {report['book_id']}",
        f"stage: {report['stage']}",
        f"tokenizer: {report['tokenizer']}",
        f"cache_hits: {report['cache_hits']}",
        f"model_calls: {report['model_calls']}",
        f"pericope_count: {report['pericope_count']}",
        f"verse_count: {report['verse_count']}",
        f"word_count: {report['word_count']}",
        f"draft_calls: {report['draft_calls']}",
        f"draft_input_tokens: {report['draft_input_tokens']}",
        f"draft_output_token_ceiling: {report['draft_output_token_ceiling']}",
        f"critique_calls: {report['critique_calls']}",
        f"critique_input_tokens: {report['critique_input_tokens']}",
        f"critique_output_token_ceiling: {report['critique_output_token_ceiling']}",
        f"revision_pericopes: {report['revision_pericopes']}",
        f"revision_input_tokens: {report['revision_input_tokens']}",
        f"revision_output_token_ceiling: {report['revision_output_token_ceiling']}",
        f"total_input_tokens: {report['total_input_tokens']}",
        f"total_output_token_ceiling: {report['total_output_token_ceiling']}",
    ]
    return "\n".join(lines) + "\n"
