# Roadmap

This is the public plan for the Modern AI Bible Translation (MABT). It replaces
the old internal `docs/PLAN.md`. Dates are omitted on purpose. Each phase
starts when the previous one is actually usable.

The binding translation rules are in [docs/TRANSLATION_SPEC.md](docs/TRANSLATION_SPEC.md).
Philosophy and merge policy are in [PHILOSOPHY.md](PHILOSOPHY.md).

## Phase 0: Repository hygiene (done)

Licenses, CI, submodule pin, junk removal, and contributor templates landed in
Step 1. Code is MIT. Translation text is CC0. See `LICENSE`, `LICENSE-CONTENT`,
and `LICENSE-DATA.md`.

## Phase 1: Documentation (this work)

README, philosophy, contributing guide, maintainers, and the public copyright
page now describe the real license split, confessional scope, and incomplete
translation status.

## Phase 2: Security and correctness

Make the current site and data honest and safer before new translation volume:

- Escape footnote HTML in the Hugo partials and in the committed site output
- Stop assigning footnote HTML with `innerHTML` in `website/assets/js/footnotes.js`
  and `website/public/js/footnotes.js`
- Mark Matthew incomplete in the data, the site, and the book selector
- Recover Daniel source JSON from the rendered HTML in
  `website/public/books/daniel/`
- Add a Hugo config so the site can be rebuilt from source
- Correct the book selector and legend so a checkmark means reviewed, not
  merely present
- Record Ephesians 3-6 as unreviewed until verified JSON and review records exist

## Phase 3: New pipeline

Rebuild translation tooling in `src/` with current models:

- Pericope-level drafting with a strong model, following the spec and glossary
- Second-model critique against the source text, the spec, and copyright
  similarity
- Provenance records: source edition, model, prompt version, reviewer, date
- Fail-closed quality checks (glossary, italics, placeholders, missing review
  fields)
- Human approval through a pull request before a verse is treated as published

## Phase 4: Books

- Re-run Ephesians as the pilot on the new pipeline, including chapters 3-6
- Finish Matthew from chapter 2 onward
- Then translate the next books one at a time, with human review on each
  pericope

## Good first issues

These tasks are concrete and do not require translating a whole book:

1. Add a Hugo config (`hugo.toml` or `website/config.toml`) that can build the
   current layouts, and document the exact Hugo 0.122.0 command.
2. Change footnote rendering so note text is escaped, then stop using
   `innerHTML` for popover content.
3. Mark Matthew chapters 2-28 as incomplete in `data/bible/matthew.json`,
   `website/content/books/matthew.md`, and the public Matthew page.
4. Remove the checkmark from Matthew in the book selector until the book is
   actually English and reviewed.
5. Extract Daniel verses, italics, and footnotes from
   `website/public/books/daniel/index.html` into source JSON under `data/`.
6. Add verified JSON (or a clearly labeled draft file) for Ephesians 3-6, or
   mark those chapters unreviewed on the site.
7. Restore missing Hugo content for the About `legend` and `spec` pages from
   the committed `website/public/about/` HTML. The copyright source is already
   in `website/content/about/copyright.md`.
8. Add a review-record schema and a fail-closed checker that rejects a verse
   JSON object missing source edition, model, prompt version, reviewer, or date.
9. Expand the mandatory glossary in `docs/TRANSLATION_SPEC.md` with public-domain
   lexicon citations only.
10. Serve `website/public/` locally and file bugs for broken navigation, missing
    books, or footnote popovers.

Open a GitHub issue before starting a large task so work is not duplicated.
Translation corrections should use the
[translation issue template](https://github.com/jimmayu/aibible/issues/new?template=translation_issue.yml).
