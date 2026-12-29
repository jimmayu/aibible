# Roadmap

This is the public plan for the Modern AI Bible Translation (MABT). It replaces
the old internal `docs/PLAN.md`. Dates are omitted on purpose. Each phase
starts when the previous one is actually usable.

The binding translation rules are in [docs/TRANSLATION_SPEC.md](docs/TRANSLATION_SPEC.md).
Philosophy and merge policy are in [PHILOSOPHY.md](PHILOSOPHY.md).
Repository shape is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Phase 0: Repository hygiene (done)

Licenses, CI, submodule pin, junk removal, and contributor templates landed in
Step 1. Code is MIT. Translation text is CC0. See `LICENSE`, `LICENSE-CONTENT`,
and `LICENSE-DATA.md`.

## Phase 1: Documentation (done)

README, philosophy, contributing guide, maintainers, and the public copyright
page describe the real license split, confessional scope, and incomplete
translation status.

## Phase 2: Security and correctness (done)

The current foundation is honest and rebuildable:

- [x] Escape footnote text and stop assigning popover HTML with `innerHTML`
- [x] Escape verse text and allow only supplied-word italics markup
- [x] Mark available books as unreviewed drafts, not complete translations
- [x] Hide Matthew 2-28 placeholders and show a not-yet-translated notice
- [x] Recover Daniel, Ephesians 3-6, and keep Matthew 1 and Ephesians 1-2 as drafts
- [x] Add a canonical verse schema in `docs/DATA_SCHEMA.md`
- [x] Add Hugo 0.122.0 config and rebuild the reader from `data/bible/`
- [x] Add a fail-closed content check and stdlib unit tests in CI

Deferred:

- Daniel will be retranslated on the new pipeline. The recovered HTML draft
  uses mixed chapter numbering and is kept only as an unreviewed archive.
- Ephesians is now an unreviewed AI draft. All 155 verses are `ai_critiqued`
  and await human review. Matthew 1 remains an unreviewed recovered draft.
- A review-record checker for published (`approved`) verses is in place at the
  schema level. Full pipeline enforcement belongs to Phase 3.
- Expanding the mandatory glossary remains a later documentation task.

## Phase 3: New pipeline

The Phase 3 design is in [docs/PIPELINE_DESIGN.md](docs/PIPELINE_DESIGN.md).
Jim accepted the defaults in that design. Ephesians ingest, segmentation,
and the offline dry-run estimator have landed. The M4 runner can draft,
critique, and revise a pericope. Dry-run stays the default. A live run needs
Jim's explicit `--allow-paid` command and the operator key.

Rebuild translation tooling in `src/` so many contributors can coordinate.
The unit of work is one pericope.

- Pericope-level drafting with a strong model, following the spec and glossary
- Second-model critique against the source text, the spec, and copyright
  similarity
- Maintainer-run model jobs by default, with `--dry-run` cost estimates and
  support for a local OpenAI-compatible endpoint
- One GitHub issue per pericope, stage labels, a Projects board queue, and
  claim rules for reviewers
- Two-key human review: one original-language reviewer and one English/style
  reviewer before `human_reviewed`
- Provenance records: source edition, model, prompt version, reviewer, date
- Fail-closed quality checks (glossary, italics, placeholders, missing review
  fields, pericope pull request scope, skipped status transitions)
- Human approval through a pull request before a verse is treated as published
- Write canonical records under `data/bible/` using `docs/DATA_SCHEMA.md`

## Phase 4: Books

- Finish human review of the AI-critiqued Ephesians pilot, including chapters 3-6
- Retranslate Daniel
- Finish Matthew from chapter 2 onward
- Then translate the next books one at a time, with human review on each
  pericope

## Good first issues

These tasks are concrete and do not require translating a whole book:

1. Add a pericope id field to the schema once the new pipeline drafts by
   passage rather than by isolated verse.
2. Add glossary checks that compare draft text with the spec terms.
3. Expand the mandatory glossary in `docs/TRANSLATION_SPEC.md` with
   public-domain lexicon citations only.
4. Serve the Hugo build locally and file bugs for navigation or footnotes.
5. Draft a human review checklist that writes `human_reviewed` records.

Open a GitHub issue before starting a large task so work is not duplicated.
Translation corrections should use the
[translation issue template](https://github.com/jimmayu/aibible/issues/new?template=translation_issue.yml).
