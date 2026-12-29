# Architecture

This note records the repository shape after the Phase 2 rebuild. The original
site and data layout mixed generated HTML, incomplete Hugo files, and several
incompatible JSON formats. The idea that survives is an open, CC0, essentially
literal translation from freely available Hebrew and Greek texts, drafted with
AI help and reviewed by humans on GitHub.

## What is canonical

| Path | Role |
| --- | --- |
| `data/source/source-texts/` | UXLC Hebrew and the Robinson-Pierpont submodule |
| `data/bible/catalog.json` | Book list and honest availability |
| `data/bible/<book_id>.json` | Canonical verse records. See [DATA_SCHEMA.md](DATA_SCHEMA.md) |
| `docs/TRANSLATION_SPEC.md` | Binding translation rules |
| `website/` | Hugo source for the public reader |
| `scripts/` | Stdlib tools for recovery, migration, and fail-closed checks |
| `tests/` | `python3 -m unittest` coverage for those tools |

The Hugo site reads `data/bible/` through a module mount. Book pages are
generated from JSON. They are not hand-maintained HTML.

## What was archived or dropped

- Rendered Daniel and Ephesians HTML used for recovery lives in
  `data/archive/rendered/`.
- Legacy verified JSON lives in `data/archive/legacy/`.
- The old `data/output/` pipeline dumps were removed. They stored Greek in the
  `translated` field and were not usable English drafts.
- The old committed `website/public/` tree, Tailwind toolchain, and incomplete
  layouts were replaced. The site is rebuilt with Hugo 0.122.0. Generated
  `website/public/` is not committed.
- Matthew chapters 2-28 placeholder Greek was dropped from canonical data and
  from the reader. Those chapters show a "Not yet translated" notice.

Existing English drafts were kept only where recovery was cheap:

- Ephesians: AI draft from the M4 runner. All 155 verses are `ai_critiqued`
  and await human review. The earlier recovered wording stays in `data/archive/`.
- Matthew 1: legacy verified JSON
- Daniel: recovered from rendered HTML

Matthew 1 and Daniel remain `review.status = draft`. Ephesians is
`ai_critiqued`. None of these books are approved.

## Review and publication

A verse moves through `draft`, `ai_critiqued`, `human_reviewed`, and
`approved`. The site labels Ephesians as an unreviewed AI draft that has been
AI-critiqued and awaits human review. Other available books stay labeled as
unreviewed drafts. A selector checkmark is reserved for a future book whose
published verses are all approved.

CI runs `scripts/check_content.py`. The check fails closed if required schema
fields are missing, if review metadata is inconsistent, or if draft text
contains Greek, Hebrew, or the `Translation of ` placeholder prefix.

## Website security

Verse text is HTML-escaped, then `*supplied words*` become `<em>` elements.
Footnote text is escaped by Hugo. Popovers clone footnote nodes. They do not
assign `innerHTML`.

## Build

```bash
cd website
hugo --minify
python3 -m http.server -d public
```

Hugo 0.122.0 is the pinned CI version. Node and Tailwind are no longer
required to build the reader.

## CI

The required `housekeeping` check still verifies licenses, secrets, source
texts, junk files, and JSON syntax. Separate jobs run the content checks,
unit tests, and the Hugo build.
