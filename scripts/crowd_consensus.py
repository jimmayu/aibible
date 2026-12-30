#!/usr/bin/env python3
"""Aggregate crowd critiques into per-verse consensus scores.

This module uses only accepted critique records and later human decisions.
It never calls a model and never sets review status to approved.
Agreement is based on the edits each critique makes to the current draft.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from crowd_config import load_config, normalize_model_id  # noqa: E402
from validate_crowd_critique import commentary_problem, load_store, save_store  # noqa: E402

FOOTNOTE_RE = re.compile(r"\^[A-Za-z0-9]+")
ITALIC_RE = re.compile(r"\*([^*]+)\*")
def normalize_rendering(text: str) -> str:
    cleaned = FOOTNOTE_RE.sub(" ", text or "")
    cleaned = cleaned.lower().replace("*", " ")
    cleaned = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in cleaned)
    return " ".join(cleaned.split())


def token_list(text: str) -> list[str]:
    return [token for token in normalize_rendering(text).split() if token]


def token_set(text: str) -> set[str]:
    return set(token_list(text))


def overlap(left: str, right: str) -> float:
    a = token_set(left)
    b = token_set(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


SENTENCE_END_RE = re.compile(r"[.!?]")


def cased_tokens(text: str) -> list[tuple[str, bool]]:
    """Return case-preserving word tokens and whether each starts a sentence.

    Footnote markers and italics asterisks are removed first. A token starts
    a sentence when it is the first word, or when the previous word was
    followed by '.', '?', or '!'.
    """
    cleaned = FOOTNOTE_RE.sub(" ", text or "").replace("*", " ")
    tokens: list[tuple[str, bool]] = []
    word: list[str] = []
    sentence_initial = True
    pending_break = False

    def flush() -> None:
        nonlocal word, sentence_initial, pending_break
        if not word:
            return
        tokens.append(("".join(word), sentence_initial))
        word = []
        sentence_initial = pending_break
        pending_break = False

    for char in cleaned:
        if char.isalnum():
            if not word and pending_break:
                sentence_initial = True
                pending_break = False
            word.append(char)
            continue
        flush()
        if SENTENCE_END_RE.match(char):
            pending_break = True
            sentence_initial = True
    flush()
    return tokens


def edit_signature(rendering: str, draft_text: str) -> tuple:
    """Return the draft-relative edits in a proposed rendering.

    Capitalization counts. A case change is ignored only when the same word
    is sentence-initial in one text and not the other, which can happen when
    a critique restructures sentence boundaries.
    """
    draft_tokens = cased_tokens(draft_text)
    proposed_tokens = cased_tokens(rendering)
    draft_words = [token.lower() for token, _initial in draft_tokens]
    proposed_words = [token.lower() for token, _initial in proposed_tokens]
    matcher = SequenceMatcher(a=draft_words, b=proposed_words, autojunk=False)
    edits = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                draft_word, draft_initial = draft_tokens[i1 + offset]
                proposed_word, proposed_initial = proposed_tokens[j1 + offset]
                if draft_word == proposed_word:
                    continue
                if draft_initial != proposed_initial:
                    continue
                edits.append(("replace", (draft_word,), (proposed_word,)))
            continue
        edits.append(
            (
                tag,
                tuple(token for token, _initial in draft_tokens[i1:i2]),
                tuple(token for token, _initial in proposed_tokens[j1:j2]),
            )
        )
    return tuple(edits)


def scoring_rendering(critique: dict, draft_text: str) -> str:
    """Verse text used for scoring, with a no-change flag or trailing commentary removed."""
    if critique.get("no_change") and draft_text:
        return draft_text
    rendering = critique.get("proposed_rendering") or ""
    if draft_text and rendering.strip().startswith(draft_text.strip()):
        rest = rendering.strip()[len(draft_text.strip()) :].strip()
        if rest and commentary_problem(rendering, draft_text):
            return draft_text
    return rendering


def italic_marks(text: str) -> tuple[str, ...]:
    return tuple(match.group(1).strip().lower() for match in ITALIC_RE.finditer(text or ""))


def footnote_marks(text: str) -> tuple[str, ...]:
    return tuple(FOOTNOTE_RE.findall(text or ""))


def finding_signature(critique: dict, draft_text: str) -> tuple:
    """Category-aware draft-relative signature.

    Fidelity and similar categories ignore incidental italics and footnote
    markers. Italics and footnote findings are compared on the markup they
    change, plus any real word edits.
    """
    rendering = scoring_rendering(critique, draft_text)
    text_edit = edit_signature(rendering, draft_text)
    category = critique.get("issue_category") or ""
    if category == "italics":
        return ("italics", italic_marks(rendering), italic_marks(draft_text), text_edit)
    if category == "footnote":
        return ("footnote", footnote_marks(rendering), footnote_marks(draft_text), text_edit)
    return ("text", text_edit)


def endorses_draft(critique: dict, draft_text: str, config: dict | None = None) -> bool:
    """A finding endorses the draft only when its scored rendering matches the draft."""
    del config
    if not draft_text:
        return False
    rendering = scoring_rendering(critique, draft_text)
    if edit_signature(rendering, draft_text):
        return False
    category = critique.get("issue_category") or ""
    if category == "italics":
        return italic_marks(rendering) == italic_marks(draft_text)
    if category == "footnote":
        return footnote_marks(rendering) == footnote_marks(draft_text)
    return True


def findings_agree(left: dict, right: dict, draft_text: str, config: dict | None = None) -> bool:
    del config
    if not draft_text:
        return normalize_rendering(scoring_rendering(left, draft_text)) == normalize_rendering(
            scoring_rendering(right, draft_text)
        )
    return finding_signature(left, draft_text) == finding_signature(right, draft_text)


def _critique_sort_key(critique: dict) -> tuple:
    return (
        critique.get("submitter") or "",
        critique.get("accepted_at") or "",
        critique.get("lease_id") or "",
        ((critique.get("agent") or {}).get("model") or "").lower(),
        critique.get("proposed_rendering") or "",
    )


def collapse_submitter_votes(
    critiques: list[dict], draft_text: str = ""
) -> tuple[list[dict], list[dict]]:
    """One account contributes one vote per verse.

    If that account's models disagree on the verse, the account abstains.
    Every finding stays visible in the returned record list.
    """
    by_login: dict[str, list[dict]] = {}
    for critique in critiques:
        by_login.setdefault(critique.get("submitter") or "", []).append(critique)
    votes = []
    visible = []
    for login in sorted(by_login):
        group = sorted(by_login[login], key=_critique_sort_key)
        signatures = {finding_signature(item, draft_text) for item in group}
        agreed = len(signatures) == 1
        representative = dict(group[0])
        representative["account_abstained"] = not agreed
        representative["account_finding_count"] = len(group)
        if agreed:
            votes.append(representative)
        for item in group:
            record = {
                "submitter": item.get("submitter") or "",
                "model": ((item.get("agent") or {}).get("model") or ""),
                "issue_category": item.get("issue_category"),
                "proposed_rendering": item.get("proposed_rendering") or "",
                "explanation": item.get("explanation") or "",
                "endorses_draft": endorses_draft(item, draft_text),
                "edit": [list(part) if isinstance(part, tuple) else part for part in finding_signature(item, draft_text)],
                "counted_vote": agreed,
                "account_abstained": not agreed,
            }
            visible.append(record)
    return votes, visible


def reputation_for(store: dict, login: str, config: dict) -> float:
    record = (store.get("reputation") or {}).get(login) or {}
    score = record.get("score", config["new_submitter_reputation"])
    return max(config["reputation_min"], min(config["reputation_max"], float(score)))


def critique_weight(
    critique: dict,
    verse_critiques: list[dict],
    store: dict,
    config: dict,
    majority_rendering: str | None,
) -> tuple[float, bool]:
    login = critique.get("submitter") or ""
    model = normalize_model_id((critique.get("agent") or {}).get("model") or "", config)
    weight = reputation_for(store, login, config)
    same_model = sum(
        1
        for other in verse_critiques
        if normalize_model_id((other.get("agent") or {}).get("model") or "", config) == model
    )
    if same_model > 1:
        weight *= config["same_model_weight"]
    outlier = False
    if majority_rendering:
        if overlap(critique.get("proposed_rendering") or "", majority_rendering) <= config[
            "outlier_overlap_max"
        ]:
            outlier = True
            weight *= config["outlier_weight"]
    return weight, outlier


def score_verse(
    verse_ref: str,
    critiques: list[dict],
    store: dict,
    config: dict,
    draft_text: str = "",
) -> dict:
    votes, findings = collapse_submitter_votes(critiques, draft_text)
    clusters: dict[tuple, list[dict]] = {}
    for vote in votes:
        signature = finding_signature(vote, draft_text)
        clusters.setdefault(signature, []).append(vote)
    majority_signature = None
    majority: list[dict] = []
    if clusters:
        majority_signature = sorted(
            clusters,
            key=lambda signature: (-len(clusters[signature]), signature),
        )[0]
        majority = clusters[majority_signature]
    if majority and endorses_draft(majority[0], draft_text) and draft_text:
        majority_rendering = draft_text
    elif majority:
        majority_rendering = sorted(majority, key=_critique_sort_key)[0]["proposed_rendering"]
    else:
        majority_rendering = ""

    weighted_majority = 0.0
    weighted_total = 0.0
    outliers = []
    models = set()
    submitters = set()
    agreed_models = set()
    for critique in critiques:
        models.add(normalize_model_id((critique.get("agent") or {}).get("model") or "", config))
        submitters.add(critique.get("submitter") or "")
    for vote in votes:
        weight, outlier = critique_weight(vote, votes, store, config, majority_rendering)
        weighted_total += weight
        if majority and findings_agree(vote, majority[0], draft_text, config):
            weighted_majority += weight
            agreed_models.add(
                normalize_model_id((vote.get("agent") or {}).get("model") or "", config)
            )
        if outlier:
            outliers.append(vote.get("dedup_key"))
    if len(votes) < 2 or weighted_total == 0:
        score = 0.0
    else:
        score = weighted_majority / weighted_total
    return {
        "verse_ref": verse_ref,
        "critique_count": len(critiques),
        "independent_votes": len(votes),
        "distinct_models": len(models),
        "distinct_submitters": len(submitters),
        "majority_rendering": majority_rendering,
        "majority_endorses_draft": bool(majority and endorses_draft(majority[0], draft_text)),
        "score": round(score, 4),
        "outlier_keys": outliers,
        "agreed_submitters": len(majority),
        "agreed_models": sorted(model for model in agreed_models if model),
        "findings": findings,
    }


def passage_verses(pericope_id: str, root: Path | None = None) -> list[str]:
    root = root or Path(__file__).resolve().parents[1]
    book_id = pericope_id.split(".", 1)[0]
    plan_path = root / "data" / "pericopes" / f"{book_id}.json"
    if not plan_path.is_file():
        return []
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    book_name = plan.get("book_name") or book_id
    for item in plan.get("pericopes") or []:
        if item.get("pericope_id") != pericope_id:
            continue
        start_ch, start_vs = (int(part) for part in item["start"].split(":"))
        end_ch, end_vs = (int(part) for part in item["end"].split(":"))
        refs = []
        draft_path = root / "data" / "bible" / f"{book_id}.json"
        if not draft_path.is_file():
            return refs
        book = json.loads(draft_path.read_text(encoding="utf-8"))
        for verse in book.get("verses") or []:
            chapter = verse["chapter"]
            number = verse["verse"]
            if (chapter, number) < (start_ch, start_vs):
                continue
            if (chapter, number) > (end_ch, end_vs):
                continue
            refs.append(f"{book_name} {chapter}:{number}")
        return refs
    return []


def draft_text_for(verse_ref: str, root: Path | None = None) -> str:
    root = root or Path(__file__).resolve().parents[1]
    parts = verse_ref.rsplit(" ", 1)
    if len(parts) != 2 or ":" not in parts[1]:
        return ""
    book_name, citation = parts
    chapter, verse = (int(part) for part in citation.split(":"))
    for path in (root / "data" / "bible").glob("*.json"):
        if path.name == "catalog.json":
            continue
        book = json.loads(path.read_text(encoding="utf-8"))
        if book.get("book_name") != book_name:
            continue
        for item in book.get("verses") or []:
            if item.get("chapter") == chapter and item.get("verse") == verse:
                return item.get("draft_text") or ""
    return ""


def score_pericope(
    pericope_id: str,
    bucket: dict,
    store: dict,
    config: dict,
    root: Path | None = None,
) -> dict:
    accepted = bucket.get("accepted") or []
    by_verse: dict[str, list[dict]] = {}
    models = set()
    submitters = set()
    for critique in accepted:
        by_verse.setdefault(critique["verse_ref"], []).append(critique)
        models.add(normalize_model_id((critique.get("agent") or {}).get("model") or "", config))
        submitters.add(critique.get("submitter") or "")
    expected = passage_verses(pericope_id, root)
    verses = [
        score_verse(
            verse_ref,
            items,
            store,
            config,
            draft_text_for(verse_ref, root),
        )
        for verse_ref, items in sorted(by_verse.items())
    ]
    covered = {verse["verse_ref"] for verse in verses}
    coverage = (len(covered) / len(expected)) if expected else 0.0
    scored = [verse["score"] for verse in verses if verse["independent_votes"] >= 2]
    pericope_score = (sum(scored) / len(scored)) if scored else 0.0
    agreed_verses = [
        verse
        for verse in verses
        if verse["agreed_submitters"] >= 2 and verse["score"] >= config["consensus_ready_score"]
    ]
    agreeing_models = set()
    for verse in agreed_verses:
        agreeing_models.update(verse.get("agreed_models") or [])
    ready = (
        len(accepted) >= config["min_critiques_for_consensus"]
        and len(agreeing_models) >= config["min_distinct_models"]
        and len(submitters) >= config["min_independent_submitters"]
        and coverage >= config["coverage_fraction"]
        and bool(agreed_verses)
        and pericope_score >= config["consensus_ready_score"]
    )
    return {
        "pericope_id": pericope_id,
        "critique_count": len(accepted),
        "distinct_models": len(models),
        "agreeing_models": sorted(agreeing_models),
        "distinct_submitters": len(submitters),
        "coverage": round(coverage, 4),
        "score": round(pericope_score, 4),
        "ready": ready,
        "verses": verses,
    }


def clamp_reputation(score: float, config: dict) -> float:
    return max(config["reputation_min"], min(config["reputation_max"], score))


def record_human_decision(
    store: dict,
    verse_ref: str,
    accepted_rendering: str,
    config: dict | None = None,
) -> dict:
    """Update reputation from a later human decision. Does not set approved."""
    config = config or load_config()
    store.setdefault("reputation", {})
    updated = []
    for bucket in (store.get("pericopes") or {}).values():
        for critique in bucket.get("accepted") or []:
            if critique.get("verse_ref") != verse_ref:
                continue
            login = critique.get("submitter") or ""
            record = store["reputation"].setdefault(
                login,
                {
                    "score": config["new_submitter_reputation"],
                    "decisions": 0,
                    "agrees": 0,
                },
            )
            draft = draft_text_for(verse_ref)
            accepted = {
                "proposed_rendering": accepted_rendering,
                "issue_category": critique.get("issue_category"),
            }
            if draft:
                agreed = finding_signature(critique, draft) == finding_signature(
                    accepted, draft
                )
            else:
                agreed = normalize_rendering(
                    scoring_rendering(critique, draft)
                ) == normalize_rendering(accepted_rendering)
            delta = (
                config["reputation_human_agree"]
                if agreed
                else config["reputation_human_disagree"]
            )
            record["score"] = clamp_reputation(float(record["score"]) + delta, config)
            record["decisions"] = int(record["decisions"]) + 1
            if agreed:
                record["agrees"] = int(record["agrees"]) + 1
            updated.append({"login": login, "agreed": agreed, "score": record["score"]})
    return {"verse_ref": verse_ref, "updated": updated, "review_status_changed": False}


def aggregate_store(store: dict, config: dict | None = None) -> dict:
    config = config or load_config()
    store.setdefault("consensus", {})
    for pericope_id, bucket in (store.get("pericopes") or {}).items():
        store["consensus"][pericope_id] = score_pericope(
            pericope_id, bucket, store, config
        )
    return store["consensus"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--record-verse")
    parser.add_argument("--accepted-rendering")
    args = parser.parse_args(argv)
    config = load_config(args.config)
    store = load_store(args.store)
    if args.record_verse:
        if not args.accepted_rendering:
            print("accepted rendering is required", file=sys.stderr)
            return 1
        result = record_human_decision(
            store, args.record_verse, args.accepted_rendering, config
        )
        save_store(args.store, store)
        print(json.dumps(result, indent=2))
        return 0
    consensus = aggregate_store(store, config)
    save_store(args.store, store)
    print(json.dumps(consensus, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
