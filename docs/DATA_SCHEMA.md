# Translation data schema

This document defines the canonical JSON shape for MABT verse records. The
future pipeline in `src/` should read and write this schema. CI validates it
with `scripts/check_content.py`.

The binding translation rules remain in [TRANSLATION_SPEC.md](TRANSLATION_SPEC.md).
Review policy is in [CONTRIBUTING.md](../CONTRIBUTING.md) and
[PHILOSOPHY.md](../PHILOSOPHY.md).

## Canonical files

| Path | Role |
| --- | --- |
| `data/bible/catalog.json` | Book list, source edition, and site availability |
| `data/bible/<book_id>.json` | Per-verse records for one book |

Older files in `data/archive/legacy/` are historical inputs. They are not the
schema the pipeline should extend.

`schema_version` for this revision is `1.0.0`.

## Book file

```json
{
  "schema_version": "1.0.0",
  "book_id": "ephesians",
  "book_name": "Ephesians",
  "testament": "NT",
  "source_edition": "Robinson-Pierpont Byzantine Majority Text (2018)",
  "versification": "english",
  "verses": []
}
```

Required book fields:

- `schema_version`
- `book_id`
- `book_name`
- `testament` (`OT` or `NT`)
- `source_edition`
- `versification` (`english`, `hebrew`, or `recovered_html`)
- `verses` (array)

Optional book fields:

- `notes` (string, used for recovery or versification notes)

## Verse record

Each verse is one object. Pericope grouping can be added later with an
optional `pericope_id`. The pipeline should still store one record per verse
so review and publication stay verse-addressable.

```json
{
  "id": "ephesians.1.1",
  "book_id": "ephesians",
  "chapter": 1,
  "verse": 1,
  "source": {
    "edition": "Robinson-Pierpont Byzantine Majority Text (2018)",
    "reference": "Ephesians 1:1"
  },
  "draft_text": "Paul, *an* apostle of Jesus Christ through *the* will of God, to the saints *who* are in Ephesus and *to the* faithful in Christ Jesus:",
  "italics": ["an", "the", "who", "to the"],
  "footnotes": [],
  "provenance": {
    "model": "unknown",
    "prompt_version": "unknown",
    "date": null,
    "notes": "Migrated from legacy verified JSON. Original model and prompt unknown."
  },
  "review": {
    "status": "draft",
    "reviewer": null,
    "approval_date": null
  }
}
```

### Required verse fields

| Field | Meaning |
| --- | --- |
| `id` | Stable id: `<book_id>.<chapter>.<verse>` |
| `book_id` | Catalog book id |
| `chapter` | Positive integer |
| `verse` | Positive integer |
| `source.edition` | UXLC or Robinson-Pierpont edition name |
| `source.reference` | Human reference, for example `Ephesians 1:1` |
| `draft_text` | English draft. Supplied words use `*asterisks*` |
| `italics` | Array of supplied-word strings |
| `footnotes` | Array of footnote objects |
| `provenance.model` | Model name, `human`, or `unknown` |
| `provenance.prompt_version` | Prompt or spec revision, or `unknown` |
| `provenance.date` | ISO date `YYYY-MM-DD`, or `null` if unknown |

Pipeline runs may also record `provenance.provider`, `provenance.prompt_hash`,
`provenance.token_usage`, `provenance.cost_usd`, `provenance.critique_model`,
and `provenance.critique_prompt_hash`. Recovered drafts may omit those fields.
| `review.status` | One of the statuses below |
| `review.reviewer` | GitHub handle, or `null` |
| `review.approval_date` | ISO date, or `null` |

### Footnotes

```json
{
  "id": "a",
  "text": "The Greek word mysterion refers to a sacred secret now revealed by God."
}
```

`id` is the inline marker. `text` is plain text. The site escapes it.

### Review status

| Status | Meaning |
| --- | --- |
| `draft` | AI or recovered draft. Not published as approved text |
| `ai_critiqued` | A second pass checked the draft. Still not human-approved |
| `human_reviewed` | A human reviewer accepted or revised the verse |
| `approved` | Maintainer approval. This is the published state |

`approved` requires `review.reviewer` and `review.approval_date`.
`human_reviewed` requires `review.reviewer`.

No current verse in this repository is `approved`. Existing drafts stay
`draft` until a review record exists.

## Catalog file

`data/bible/catalog.json` lists every book in Protestant order:

```json
{
  "schema_version": "1.0.0",
  "books": [
    {
      "book_id": "ephesians",
      "book_name": "Ephesians",
      "testament": "NT",
      "status": "draft",
      "available": true,
      "chapters_available": [1, 2, 3, 4, 5, 6],
      "notes": "Unreviewed draft."
    }
  ]
}
```

Catalog `status` values:

- `not_started`
- `draft`
- `partial_draft`

A checkmark on the site is reserved for a future state where every published
verse in the book is `approved`. No book currently qualifies.

## Fail-closed checks

CI rejects a `data/bible/<book_id>.json` verse when:

- a required field is missing
- `review.status` is not one of the four allowed values
- `draft_text` or a footnote contains Greek or Hebrew script
- `draft_text` or a footnote contains the placeholder prefix `Translation of `
- a verse is `approved` without reviewer and approval date

Placeholder Greek must not be stored as `draft_text`. Untranslated chapters
are omitted from `verses` and named in the catalog notes.

## Italics

`draft_text` stores supplied words as `*like this*`. The site escapes the
whole string, then turns those markers into `<em>` elements. No other HTML
from the JSON is rendered.
