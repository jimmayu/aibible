"""Read and write pericope verse records and critique artifacts."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from mabt.paths import SOURCE_EDITION


def book_path(root: Path, book_id: str) -> Path:
    return root / "data" / "bible" / f"{book_id}.json"


def critique_path(root: Path, pericope_id: str) -> Path:
    return root / "data" / "critique" / f"{pericope_id}.json"


def state_path(root: Path, book_id: str, pericope_id: str) -> Path:
    return root / "data" / "runs" / book_id / f"{pericope_id}.json"


def ledger_path(root: Path) -> Path:
    return root / "data" / "runs" / "spend-ledger.json"


def failed_response_path(root: Path, book_id: str, pericope_id: str, stage: str) -> Path:
    return root / "data" / "runs" / book_id / pericope_id / f"failed-{stage}.json"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def verse_index(book: dict) -> dict[tuple[int, int], dict]:
    return {(verse["chapter"], verse["verse"]): verse for verse in book["verses"]}


def pipeline_draft_ready(
    verse: dict, draft_hash: str, model: str, revision_hash: str | None = None
) -> bool:
    provenance = verse.get("provenance") or {}
    allowed = {draft_hash}
    if revision_hash:
        allowed.add(revision_hash)
    return (
        provenance.get("prompt_hash") in allowed
        and provenance.get("model") == model
        and verse.get("review", {}).get("status") in {"draft", "ai_critiqued"}
        and bool(verse.get("draft_text"))
    )


def pipeline_critique_ready(verse: dict, critique_hash: str, model: str) -> bool:
    provenance = verse.get("provenance") or {}
    return (
        verse.get("review", {}).get("status") == "ai_critiqued"
        and provenance.get("critique_prompt_hash") == critique_hash
        and provenance.get("critique_model") == model
    )


def apply_draft(
    book: dict,
    source_verses: list[dict],
    draft_verses: list[dict],
    provenance: dict,
    pericope_id: str,
) -> None:
    by_key = verse_index(book)
    for source, draft in zip(source_verses, draft_verses):
        record = by_key[(source["chapter"], source["verse"])]
        record["pericope_id"] = pericope_id
        record["draft_text"] = draft["draft_text"]
        record["italics"] = list(draft["italics"])
        record["footnotes"] = list(draft["footnotes"])
        record["source"] = {
            "edition": SOURCE_EDITION,
            "reference": source["published_ref"],
            "source_reference": source["source_ref"],
        }
        record["provenance"] = dict(provenance)
        record["review"] = {
            "status": "draft",
            "reviewer": None,
            "approval_date": None,
        }


def apply_critique(
    book: dict,
    source_verses: list[dict],
    provenance_update: dict,
) -> None:
    by_key = verse_index(book)
    for source in source_verses:
        record = by_key[(source["chapter"], source["verse"])]
        provenance = dict(record.get("provenance") or {})
        provenance.update(provenance_update)
        record["provenance"] = provenance
        record["review"] = {
            "status": "ai_critiqued",
            "reviewer": None,
            "approval_date": None,
        }


def draft_provenance(
    *,
    provider: str,
    model: str,
    prompt_version: str,
    prompt_hash: str,
    usage: dict,
    cost_usd: float,
) -> dict:
    return {
        "provider": provider,
        "model": model,
        "prompt_version": prompt_version,
        "prompt_hash": prompt_hash,
        "date": date.today().isoformat(),
        "token_usage": usage,
        "cost_usd": cost_usd,
    }
