"""Build draft and critique prompts without calling a model."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from mabt.config import (
    CRITIQUE_REASONING_CEILING,
    CRITIQUE_VISIBLE_FLOOR,
    CRITIQUE_VISIBLE_PER_VERSE,
    DRAFT_REASONING_CEILING,
    DRAFT_VISIBLE_FLOOR,
    DRAFT_VISIBLE_PER_VERSE,
    request_max_tokens,
    visible_token_ceiling,
)
from mabt.paths import GLOSSARY_PATH, PROMPTS_DIR, SPEC_PATH
from mabt.segment import iter_range, load_pericopes
from mabt.tokens import count_tokens


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def prompt_hash(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def prompt_version(prompt_id: str, body: str) -> str:
    return f"{prompt_id}@{prompt_hash(body)}"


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
            conservative_draft_standin(selected),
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
        draft_visible = visible_token_ceiling(
            verse_count, DRAFT_VISIBLE_PER_VERSE, DRAFT_VISIBLE_FLOOR
        )
        critique_visible = visible_token_ceiling(
            verse_count, CRITIQUE_VISIBLE_PER_VERSE, CRITIQUE_VISIBLE_FLOOR
        )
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
                "draft_visible_token_ceiling": draft_visible,
                "critique_visible_token_ceiling": critique_visible,
                "draft_output_token_ceiling": request_max_tokens(
                    draft_visible, DRAFT_REASONING_CEILING
                ),
                "critique_output_token_ceiling": request_max_tokens(
                    critique_visible, CRITIQUE_REASONING_CEILING
                ),
                "draft_max_tokens": request_max_tokens(
                    draft_visible, DRAFT_REASONING_CEILING
                ),
                "critique_max_tokens": request_max_tokens(
                    critique_visible, CRITIQUE_REASONING_CEILING
                ),
                "draft_reasoning_ceiling": DRAFT_REASONING_CEILING,
                "critique_reasoning_ceiling": CRITIQUE_REASONING_CEILING,
                "draft_prompt_hash": prompt_hash(draft_template),
                "critique_prompt_hash": prompt_hash(critique_template),
                "source_verses": selected,
                "context": context,
                "source_block": source_block,
                "title": pericope["title"],
                "start": pericope["start"],
                "end": pericope["end"],
            }
        )
    return packets


def _templates() -> tuple[str, str, str, str, str]:
    return (
        read_text(SPEC_PATH),
        read_text(GLOSSARY_PATH),
        read_text(PROMPTS_DIR / "draft.md"),
        read_text(PROMPTS_DIR / "critique.md"),
        read_text(PROMPTS_DIR / "revision.md"),
    )


def conservative_draft_standin(verses: list[dict]) -> list[dict]:
    """Dry-run stand-in larger than a normal draft, so critique input is bounded."""
    standin = []
    for verse in verses:
        standin.append(
            {
                "ref": verse["published_ref"],
                "draft_text": "x" * 800,
                "italics": [],
                "footnotes": [{"id": "a", "text": "x" * 240}],
                "rationale": "x" * 400,
            }
        )
    return standin


def build_critique_prompt(packet: dict, draft_verses: list[dict]) -> str:
    spec, glossary, _draft, critique_template, _revision = _templates()
    draft = json.dumps(draft_verses, ensure_ascii=False, indent=2)
    return critique_template.format(
        spec=spec,
        glossary=glossary,
        pericope_id=packet["pericope_id"],
        start=packet["start"],
        end=packet["end"],
        title=packet["title"],
        source=packet["source_block"],
        context=packet["context"],
        draft=draft,
    )


def build_revision_prompt(
    packet: dict,
    draft_verses: list[dict],
    critique: dict,
    loop: int,
) -> str:
    spec, glossary, _draft, _critique, revision_template = _templates()
    return revision_template.format(
        spec=spec,
        glossary=glossary,
        pericope_id=packet["pericope_id"],
        start=packet["start"],
        end=packet["end"],
        title=packet["title"],
        loop=loop,
        source=packet["source_block"],
        context=packet["context"],
        draft=json.dumps(draft_verses, ensure_ascii=False, indent=2),
        critique=json.dumps(critique, ensure_ascii=False, indent=2),
    )


def revision_prompt_meta() -> tuple[str, str]:
    body = read_text(PROMPTS_DIR / "revision.md")
    return prompt_version("revision", body), prompt_hash(body)
