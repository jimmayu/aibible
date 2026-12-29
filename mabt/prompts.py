"""Build draft and critique prompts without calling a model."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from mabt.paths import GLOSSARY_PATH, PROMPTS_DIR, SPEC_PATH
from mabt.segment import iter_range, load_pericopes
from mabt.tokens import count_tokens


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def prompt_version(prompt_id: str, body: str) -> str:
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return f"{prompt_id}@{digest}"


def format_tokens(verses: list[dict]) -> str:
    lines = []
    for verse in verses:
        parts = [
            f"{token['surface']}/{token['lemma_hint']}/{token['strong']}/{token['morph']}"
            for token in verse["tokens"]
        ]
        lines.append(f"{verse['published_ref']}: {' '.join(parts)}")
    return "\n".join(lines)


def neighbor_context(pericopes: list[dict], index: int, verses: list[dict]) -> str:
    chunks = []
    if index > 0:
        prev = pericopes[index - 1]
        chunks.append(
            "PREVIOUS CONTEXT ONLY\n"
            + format_tokens(iter_range(prev["start"], prev["end"], verses))
        )
    if index + 1 < len(pericopes):
        nxt = pericopes[index + 1]
        chunks.append(
            "NEXT CONTEXT ONLY\n"
            + format_tokens(iter_range(nxt["start"], nxt["end"], verses))
        )
    return "\n\n".join(chunks)


def build_packets(book_id: str, source: dict) -> list[dict]:
    plan = load_pericopes(book_id)
    spec = read_text(SPEC_PATH)
    glossary = read_text(GLOSSARY_PATH)
    draft_template = read_text(PROMPTS_DIR / "draft.md")
    critique_template = read_text(PROMPTS_DIR / "critique.md")
    packets = []
    pericopes = plan["pericopes"]
    for index, pericope in enumerate(pericopes):
        selected = iter_range(pericope["start"], pericope["end"], source["verses"])
        source_block = format_tokens(selected)
        context = neighbor_context(pericopes, index, source["verses"])
        draft_prompt = draft_template.format(
            spec=spec,
            glossary=glossary,
            pericope_id=pericope["pericope_id"],
            start=pericope["start"],
            end=pericope["end"],
            title=pericope["title"],
            source=source_block,
            context=context,
        )
        draft_placeholder = json.dumps(
            [
                {
                    "ref": verse["published_ref"],
                    "draft_text": "[draft pending]",
                }
                for verse in selected
            ],
            ensure_ascii=False,
            indent=2,
        )
        critique_prompt = critique_template.format(
            spec=spec,
            glossary=glossary,
            pericope_id=pericope["pericope_id"],
            start=pericope["start"],
            end=pericope["end"],
            title=pericope["title"],
            source=source_block,
            context=context,
            draft=draft_placeholder,
        )
        verse_count = len(selected)
        packets.append(
            {
                "pericope_id": pericope["pericope_id"],
                "verse_count": verse_count,
                "draft_prompt": draft_prompt,
                "critique_prompt": critique_prompt,
                "draft_prompt_version": prompt_version("draft", draft_template),
                "critique_prompt_version": prompt_version("critique", critique_template),
                "draft_input_tokens": count_tokens(draft_prompt),
                "critique_input_tokens": count_tokens(critique_prompt),
                "draft_output_token_ceiling": verse_count * 120,
                "critique_output_token_ceiling": verse_count * 80,
            }
        )
    return packets
