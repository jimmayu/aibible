"""Dry-run issue plan. Live GitHub issue creation is out of scope."""

from __future__ import annotations

from mabt.segment import validate_segmentation


def format_range(start: str, end: str) -> str:
    start_chapter, start_verse = start.split(":")
    end_chapter, end_verse = end.split(":")
    if start_chapter == end_chapter:
        return f"{start_chapter}:{start_verse}-{end_verse}"
    return f"{start}-{end}"


def issue_plan(book_id: str) -> list[dict]:
    plan = validate_segmentation(book_id)
    issues = []
    for pericope in plan["pericopes"]:
        issues.append(
            {
                "pericope_id": pericope["pericope_id"],
                "title": (
                    f"{pericope['pericope_id']} {plan['book_name']} "
                    f"{format_range(pericope['start'], pericope['end'])}: "
                    f"{pericope['title']}"
                ),
                "labels": [
                    "needs-draft",
                    f"book:{book_id}",
                    f"pericope:{pericope['pericope_id']}",
                ],
                "start": pericope["start"],
                "end": pericope["end"],
            }
        )
    return issues


def format_issue_plan(book_id: str) -> str:
    lines = [f"dry-run issues for {book_id}", "github_writes: 0"]
    for issue in issue_plan(book_id):
        labels = ",".join(issue["labels"])
        lines.append(f"{issue['pericope_id']}\t{issue['title']}\t{labels}")
    return "\n".join(lines) + "\n"
