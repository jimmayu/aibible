# Phase 3 translation pipeline design

This document designs the Phase 3 pipeline for the Modern AI Bible
Translation (MABT). Jim accepted the 18 defaults in section 16. Later
sections record implementation that has landed. Crowd critique tooling is
described in section 18. Official drafting still spends no model credits
until Jim approves a run.

The binding translation rules remain in
[TRANSLATION_SPEC.md](TRANSLATION_SPEC.md). Philosophy and merge policy are in
[../PHILOSOPHY.md](../PHILOSOPHY.md). Canonical records are defined in
[DATA_SCHEMA.md](DATA_SCHEMA.md). Repository shape is in
[ARCHITECTURE.md](ARCHITECTURE.md). Lessons from earlier book work are in
[METHODOLOGY.md](METHODOLOGY.md). If this design conflicts with the spec, the
spec wins.

Jim Rosick ([@jimmayu](https://github.com/jimmayu)) is the maintainer and
final approver. See [../MAINTAINERS.md](../MAINTAINERS.md).

## 1. Purpose

MABT is an open, CC0, essentially literal English translation drafted by AI
from freely available original-language texts. Humans review and approve the
text on GitHub. The project is confessionally Reformed. That lens stays
subordinate to grammatical-historical exegesis.

Phase 2 left honest unreviewed drafts in `data/bible/`. All of that English
is expendable. Ephesians is the pilot book to re-run.

Jim originally planned to do most of the work himself. The pipeline is now
structured so many contributors can coordinate. The unit of work is one
pericope. Models draft and critique. People claim review work, open one pull
request per pericope, and leave an audit trail.

No paid model or API call happens without Jim's explicit OK. The design works
with a local OpenAI-compatible endpoint (LM Studio) and with hosted providers.
Every run prints token and cost estimates before spending.

## 2. Current inputs the pipeline must respect

| Input | What the pipeline uses |
| --- | --- |
| UXLC Hebrew | `data/source/source-texts/tanach/Books/*.xml`. UXLC 2.4 (27.5), Oct 2025. Verses contain `<w>` words with vowels and cantillation. Ketiv/qere pairs use `<k>` and `<q>`. UXLC has no morphology. |
| Torah `*.DH.xml` | Documentary Hypothesis markup. Out of scope for translation ingest. |
| Robinson-Pierpont Greek | Submodule pinned at `27a45ff1b7be6c17ccbfeac414f3f55732ae8e28` (RP 2018). Prefer accented `csv-unicode/ccat/no-variants/` for the running text, `csv-unicode/strongs/with-parsing/` for Strong's numbers and parsing, and `csv-unicode/ccat/with-variants/` only as a public-domain apparatus aid. |
| Canonical drafts | `data/bible/ephesians.json` (155 verses, all `ai_critiqued`, awaiting human review), `daniel.json` (361 recovered verses, mixed numbering), `matthew.json` (chapter 1 only). |
| Spec glossary | Short mandatory list in the spec. Phase 3 needs a machine-readable copy. |
| Benchmarks | [../tests/BENCHMARK.md](../tests/BENCHMARK.md) is still a draft checklist. |
| Local model hint | `.env.example` already names `LM_STUDIO_URL` and `LM_STUDIO_MODEL`. |

Measured source sizes used later for token estimates:

| Corpus | Verses | Words | Notes |
| --- | --- | --- | --- |
| Ephesians (RP accented CSV) | 155 | 2,459 Greek words | Current English draft is about 3,004 words |
| New Testament | 7,953 | 140,149 Greek words | Accented no-variants CSV, excluding `PA` and `ACT24` |
| Old Testament (UXLC) | 23,213 | 304,223 Hebrew/Aramaic words | Primary book XML, excluding `*.DH.xml` |

## 3. Design principles

1. One pericope is one issue, one claim lane, and one pull request.
2. AI may draft and critique. Humans decide.
3. Maintainer-run models produce drafts and critiques so contributors need no
   API keys and every verse shares pinned model and prompt versions.
4. Two human keys are required before `human_reviewed`: one original-language
   reviewer and one English/style reviewer.
5. Jim, or a delegated book lead, gives final `approved` on merge.
6. CI fails closed on skipped status transitions, out-of-scope file edits, and
   missing review fields.
7. Glossary changes travel in separate pull requests because they affect every
   book.
8. Cost stays visible. `--dry-run` is the default first step of any run.
9. Copyrighted modern translations and critical editions never enter the
   repository.

## 4. End-to-end flow

```mermaid
flowchart TD
  ingest[Ingest UXLC and Robinson-Pierpont]
  map[Versification map]
  segment[Pericope segmentation]
  issues[Open one GitHub issue per pericope]
  dry[Dry-run token and cost estimate]
  draft[Maintainer-run draft]
  critique[Second-model critique]
  screen[Copyright-similarity screen]
  revise[Revision loop]
  lang[Language review claim]
  eng[English review claim]
  pr[One PR per pericope]
  merge[Book lead or Jim merge]
  approved[Verses marked approved]

  ingest --> map --> segment --> issues
  issues --> dry --> draft --> critique --> screen --> revise
  revise --> lang --> eng --> pr --> merge --> approved
  screen -->|blocking finding| revise
  critique -->|blocking finding| revise
```

Source ingestion, versification mapping, and segmentation are deterministic
and local. They need no model. Draft, critique, and revision use the provider
layer in section 8. Human work starts when an issue reaches
`needs-language-review`.

## 5. Multi-contributor coordination

This is the operating system for the project. Later sections assume it.

### 5.1 Unit of work

The unit of work is one pericope: a passage of about 10 to 20 verses, never
more than one chapter, matching [METHODOLOGY.md](METHODOLOGY.md).

Each pericope has:

- a stable `pericope_id`, for example `ephesians.p01`
- a verse range in published numbering
- one GitHub issue
- one pull request when review is ready
- verse records that carry the same `pericope_id`

A script generates the issues after segmentation. Re-running the script is
idempotent: it updates the existing issue for a `pericope_id` and does not
open duplicates.

### 5.2 Labels and the Projects board

Each pericope issue carries exactly one stage label and one book label.

| Stage label | Meaning |
| --- | --- |
| `needs-draft` | Source packet is ready. Waiting for a maintainer-run draft. |
| `needs-critique` | Draft exists. Waiting for second-model critique and automated gates. |
| `needs-language-review` | Critique is attached. Waiting for a Hebrew or Greek reviewer. |
| `needs-english-review` | Language review is recorded. Waiting for an English/style reviewer. |
| `approved` | Merged and published. Issue closes. |

Book labels use the catalog id, for example `book:ephesians`.

Helper labels:

| Label | Use |
| --- | --- |
| `good first issue` | Short English-review or checklist tasks for newcomers |
| `dispute` | Translation or theological disagreement |
| `glossary` | Glossary change that needs broader review |
| `blocked` | Waiting on Jim, a source bug, or a schema change |
| `stale-claim` | Applied when a claim is auto-released |

A GitHub Projects board is the queue. Columns match the stage labels. The
board is the place contributors look for work. Issue labels remain the source
of truth so a script can rebuild the board.

### 5.3 Claiming

Contributors claim work by assigning themselves, or by commenting `/claim` if
they lack permission to self-assign. A GitHub Action then assigns them when
the claim is valid.

Rules:

- One assignee per stage on a pericope issue.
- Newcomers may hold only one claim per stage at a time.
- A language reviewer claims `needs-language-review`. An English reviewer
  claims `needs-english-review`. The same person may not fill both keys on
  the same pericope.
- Maintainers and listed book leads are exempt from the one-claim cap.
- A claim with no review comment and no linked pull request for **N days**
  is released automatically. Recommended default: **7 days**.
- The stale-claim Action unassigns the person, comments that the claim
  expired, and returns the issue to the unclaimed queue.

`/unclaim` releases a claim immediately.

### 5.4 Who runs the models

Two options:

| Option | How it works | Strengths | Weaknesses |
| --- | --- | --- | --- |
| **(a) Maintainer-run** | Jim, or a later delegated operator, starts drafting and critique locally or through a manually triggered GitHub Action. Model name, prompt hash, and provider stay pinned. Contributors never receive API keys. | Consistent provenance, one cost center, Jim can refuse spend, local LM Studio works, no key leakage from forks | Throughput depends on the operator; contributors wait for drafts |
| **(b) Contributor-run** | Reviewers draft with their own models and keys, then attach provenance. | More parallel drafting | Mixed models and prompts, uneven quality, leaked keys, harder cost control, harder CI verification |

**Recommended default: (a) for draft, critique, and revision.** Contributors
focus on language review, English review, disputes, glossary proposals, and
engineering. Option (b) stays closed unless Jim later grants a named operator
the same pinned config.

Why (a) fits this project:

- Jim is budget-minded. One operator sees the dry-run estimate and decides.
- Provenance stays comparable across books.
- Fork pull requests cannot read repository secrets, so a contributor Action
  that called a hosted model would be unsafe.
- Review quality is the scarce resource. People who can read Greek or Hebrew
  should spend time on the text.

The draft Action is `workflow_dispatch` only. It never runs on pull request
from a fork. Secrets stay in the maintainer environment or in Jim's local
`.env`.

### 5.5 Review roles and the two-key rule

| Role | What they do | What they cannot do |
| --- | --- | --- |
| Language reviewer | Check the draft against UXLC or Robinson-Pierpont, morphology where present, italics, glossary, and footnotes | Approve their own English review on the same pericope |
| English/style reviewer | Check formal English, readability, italics rendering, footnote clarity, and spec style | Override a language finding without a recorded rationale |
| Book lead | Queue the book, settle ordinary disputes, merge pericopes in that book | Change the spec or glossary alone |
| Maintainer (Jim) | Final say, spend approval, confessional scope, glossary and spec changes | Skip review records |
| Engineer | Pipeline, CI, board automation, ingest | Mark verses `approved` |
| Theological reviewer | Check that the Reformed lens stayed subordinate to exegesis | Rewrite a verse to force a doctrinal outcome |

A verse moves to `human_reviewed` only when both of these are recorded:

1. `review.language_reviewer`
2. `review.english_reviewer`

Those two GitHub handles must be different. Each reviewer records the date.
Jim or the book lead then merges. Merge is the publication step that sets
`approved`.

`CODEOWNERS` stays `* @jimmayu` until book leads exist. After Jim names a
lead, add a line such as `data/bible/ephesians.json @book-lead-handle` while
keeping Jim as a required owner.

### 5.6 REVIEWERS.md policy

Create `REVIEWERS.md` when Phase 3 implementation starts. Proposed earning
path:

| Status | How a person earns it |
| --- | --- |
| Newcomer | GitHub account, DCO sign-off, agrees to the confessional scope and copyright rules |
| English reviewer | 3 accepted English reviews, or Jim's direct appointment |
| Language reviewer | Demonstrated Hebrew or Greek skill on 2 sample pericopes, plus Jim or a book lead's confirmation |
| Book lead | Language or English reviewer with a record of careful reviews, appointed by Jim |
| Theological reviewer | Confirmed by Jim; public-domain sources only |

`REVIEWERS.md` lists GitHub handles, roles, books, and the date status was
granted. Removal is Jim's decision and is recorded in the same file.

### 5.7 Conflict avoidance

- One pull request per pericope.
- That pull request may change only the verse records in the declared
  `pericope_id`, plus the matching critique artifact and the issue link.
- CI rejects a pull request that edits verses outside the declared pericope.
- CI rejects skipped status transitions, for example `draft` straight to
  `approved`.
- Two open pull requests for the same `pericope_id` fail CI.
- Glossary edits use a `glossary` pull request that touches
  `docs/glossary.json` (proposed) and the spec. They do not ride along with a
  pericope pull request.
- Spec edits are maintainer-only.

### 5.8 Disputes

Add a translation-dispute issue template. It asks for the pericope, the
source citation, the current MABT line, the proposed line, and a
grammatical-historical rationale. It forbids pasted copyrighted translations.

Resolution path:

1. Language and English reviewers try to settle the point on the pericope
   issue.
2. If they disagree, open a dispute issue and label it `dispute`.
3. Record the decision as a short ADR-style note under `docs/decisions/`,
   with context, options, decision, and date.
4. Jim has the final say, within the confessional scope and the spec. The
   text is never altered to fit a theological grid.

### 5.9 Onboarding from the X thread

People arriving from a public call should be able to help on day one without
running a model.

Proposed path:

1. Read [../PHILOSOPHY.md](../PHILOSOPHY.md), the spec, and `REVIEWERS.md`.
2. Pick a role quickstart in [../CONTRIBUTING.md](../CONTRIBUTING.md):
   language reviewer, English reviewer, engineer, or theological reviewer.
3. Start with a `good first issue`: an English-review checklist on a short
   Ephesians pericope, a glossary check, or a board/CI bug.
4. Sign commits with the DCO.
5. Claim only one review at a time until listed in `REVIEWERS.md`.

### 5.10 Issue and pull request lifecycle

```mermaid
flowchart TD
  created[Issue opened: needs-draft]
  drafted[Action writes draft: needs-critique]
  critiqued[Action writes critique: needs-language-review]
  langClaim[Language reviewer claims]
  langDone[Language key recorded: needs-english-review]
  engClaim[English reviewer claims]
  prOpen[PR opened for that pericope only]
  ci[CI: schema, scope, two keys, glossary]
  keys[Both review keys present]
  merge[Jim or book lead merges]
  done[Status approved, issue closed]

  created --> drafted --> critiqued --> langClaim --> langDone
  langDone --> engClaim --> prOpen --> ci --> keys --> merge --> done
  langClaim -->|stale N days| critiqued
  engClaim -->|stale N days| langDone
  ci -->|fail closed| prOpen
```

The pull request body is generated. It shows the source text, the draft, the
critique findings, the footnotes, the spec clauses that apply, both reviewer
handles, and the prompt hashes.

## 6. Pipeline stages

### 6.1 Source ingestion

Ingest writes a normalized verse and token form. It does not translate.

**Hebrew and Aramaic.** Parse each primary UXLC book XML. For every `<v>`,
emit tokens from `<w>`, and keep ketiv `<k>` with qere `<q>`. Preserve the
pointed text. Also emit a consonants-only form for search. Record UXLC notes
when present. Morphology is absent in UXLC, so OT tokens carry `morph: null`
until a later public-domain morphology source is approved.

**Greek.** Join three public-domain views of the same pinned submodule:

- accented running text from `csv-unicode/ccat/no-variants/`
- Strong's number and parsing from `csv-unicode/strongs/with-parsing/`
- optional apparatus notes from `csv-unicode/ccat/with-variants/`

Robinson's `source/` Beta Code files remain the upstream source of truth if a
Unicode conversion is in doubt. TEI-XML is a secondary collation aid. It has
no accents.

Normalized verse object, stored under a generated path such as
`data/source/normalized/<book_id>.json` (generated files stay unedited by hand):

```json
{
  "book_id": "ephesians",
  "source_edition": "Robinson-Pierpont Byzantine Majority Text (2018)",
  "source_ref": "Ephesians 1:1",
  "published_ref": "Ephesians 1:1",
  "tokens": [
    {
      "i": 1,
      "surface": "Παῦλος",
      "lemma_hint": "παυλος",
      "strong": "3972",
      "morph": "N-NSM"
    }
  ]
}
```

### 6.2 Versification mapping

UXLC uses Hebrew chapter and verse numbers. The reader and catalog use
English Protestant numbering. The recovered Daniel draft mixed the two
systems. The pipeline stores both references and publishes English numbering.

| Book | UXLC numbering | Published English numbering |
| --- | --- | --- |
| Daniel | 3:31-33, then 4:1-34; 5:31, then 6:1-28 | 4:1-3 are Hebrew 3:31-33; 4:4-37 are Hebrew 4:1-34; 6:1 is Hebrew 5:31; 6:2-29 are Hebrew 6:1-28 |
| Joel | 4 chapters: 2:1-27, 3:1-5, 4:1-21 | English 2:28-32 are Hebrew 3:1-5; English 3 is Hebrew 4 |
| Malachi | 3 chapters; 3:19-24 | English 4:1-6 are Hebrew 3:19-24 |

Other known differences, including Psalm superscriptions counted as verse 1
in UXLC, belong in the same mapping table before those books are drafted.
Daniel currently has 357 UXLC verses and 361 recovered HTML verses. The
re-translation uses the map and drops the mixed recovered numbering.

Each canonical verse keeps:

- `chapter` and `verse` in published numbering
- `source.reference` as the published citation
- `source.source_reference` as the UXLC or Robinson-Pierpont citation

### 6.3 Pericope segmentation

A checked-in segmentation file, `data/pericopes/<book_id>.json`, lists
`pericope_id`, start verse, end verse, and a short neutral title. Ephesians
can start from natural breaks such as 1:1-2, 1:3-14, and 1:15-23. A language
reviewer may propose a split or join before drafting starts. After drafting,
a boundary change requires a new issue plan and Jim's OK.

The issue generator reads this file. Segmentation is therefore reviewable
before any model spend.

### 6.4 Drafting

Drafting is passage-level. The prompt includes:

- the pinned spec clauses
- the machine-readable glossary
- the pericope source tokens with morphology where available
- a context window: the previous pericope and the next pericope, marked as
  context only
- output schema: verse English with `*supplied words*`, italics list,
  footnotes, and a short rationale

The model returns one object per verse. The writer fills `data/bible/`
records at status `draft`, with real `provenance.model`,
`provenance.prompt_version`, and `provenance.date`.

Bulk chapter or book dumps are out of policy. Earlier Matthew work lost
detail that way.

### 6.5 Automated critique

A second model, ideally from a different family than the drafter, critiques
each pericope. The critique checks:

- fidelity to the source tokens
- spec compliance
- italics for supplied words
- footnote needs, including glossary departures
- theological lens bounded by exegesis
- placeholder or source-script leakage

Critique output is stored as `data/critique/<pericope_id>.json`. It does not
approve a verse. After a passing critique, records move to `ai_critiqued`
and the issue moves to `needs-language-review`.

If only one local model is available, the same model may critique with a
different prompt. The critique artifact records `same_model: true` so
reviewers know the second pass is weaker.

### 6.6 Copyright-similarity screening

The repository may store public-domain English references only, for example
KJV, ASV 1901, Young's Literal Translation, Darby, and Webster 1833. Those
files, if added later, stay under their public-domain terms and are used as
comparison aids.

Screening has two layers:

1. **In-repo n-gram check** against the public-domain references and against
   already approved MABT verses. High overlap with a public-domain literal
   translation is common and is not, by itself, a fault. The check flags
   long distinctive runs for human eyes.
2. **Local-only check** against copyrighted modern translations that a
   reviewer already owns. That checker runs on the reviewer's machine. It
   may print verse ids, overlap scores, and n-gram lengths. It must not
   write copyrighted text, or reconstructable excerpts, into the repository,
   issues, pull requests, or CI logs.

Legal caveats, stated plainly:

- Treat this screening as project hygiene. Copyright questions belong with qualified counsel.
- Independent literal translations often share short phrases.
- Distinctive modern wording is the risk.
- Storing hashes of short copyrighted n-grams can still be sensitive if the
  hashes can be reversed. Prefer local-only comparison.
- A human reviewer still has to read the draft. A low similarity score does
  not prove originality.

A blocking similarity finding returns the pericope to revision. The finding
cites MABT wording and a public-domain comparison, or a local score with no
copyrighted quotation.

### 6.7 Revision loop

Revision re-runs one pericope with the critique findings and the reviewer
notes. It does not re-draft the whole book. Cap automatic revision at two
loops. After that, the issue stays with the human reviewers.

### 6.8 Human review

Human review follows section 5. The language reviewer reads source, draft,
critique, and footnotes. The English reviewer reads the same packet for
style and spec form. Either reviewer may edit the verse text in the
pericope pull request. Any English change after the first key requires the
other reviewer to re-check.

## 7. Proposed repository layout for Phase 3

These paths are proposed. This design pull request does not add them.

| Path | Role |
| --- | --- |
| `src/` | Pipeline package |
| `prompts/` | Versioned prompt files |
| `prompts/manifest.json` | Prompt id, path, and SHA-256 |
| `docs/glossary.json` | Machine-readable glossary |
| `docs/decisions/` | ADR-style dispute notes |
| `data/pericopes/` | Segmentation files |
| `data/source/normalized/` | Generated tokenized source |
| `data/critique/` | Critique artifacts |
| `REVIEWERS.md` | Reviewer roster and earning rules |
| `.github/workflows/draft.yml` | Manual draft/critique Action |
| `.github/workflows/claims.yml` | `/claim`, `/unclaim`, stale release |
| `.github/ISSUE_TEMPLATE/pericope.yml` | Generated issue body shape |
| `.github/ISSUE_TEMPLATE/dispute.yml` | Dispute template |

## 8. Provider abstraction

All model calls go through one OpenAI-compatible client.

| Setting | Purpose |
| --- | --- |
| `MABT_BASE_URL` | LM Studio default `http://localhost:1234/v1`, or a hosted base URL |
| `MABT_API_KEY` | Local dummy key or hosted key. Never committed. |
| `MABT_DRAFT_MODEL` | Pinned draft model id |
| `MABT_CRITIQUE_MODEL` | Pinned critique model id, preferably different |
| `MABT_TEMPERATURE` | Default `0` |
| `MABT_SEED` | Used when the provider supports it |
| `MABT_MAX_RETRIES` | Default `3` |
| `MABT_TIMEOUT_S` | Per-request timeout |

Required behavior:

- **Prompt versioning.** Prompts live in `prompts/`. `prompt_version` is
  `<id>@<sha256>`. Changing a prompt changes the hash and invalidates cache.
- **Deterministic settings.** Temperature 0, fixed top_p, seed when
  available. Local models can still drift; provenance records the actual
  model id returned by the server.
- **Caching.** Cache key is a hash of model, prompt hash, glossary hash,
  source token hash, and context ids. Cache hits spend no tokens.
- **Rate limits.** Honor `Retry-After`. Back off exponentially. Fail the run
  after the retry cap. Do not skip a failed pericope silently.
- **`--dry-run`.** Builds every prompt, counts tokens with a declared
  tokenizer or a conservative character heuristic, prints input tokens,
  output-token ceilings, cache hits, and cost if local price config is
  present. Dry-run makes no model call.
- **Spend gate.** Hosted calls require `--allow-paid` after Jim's OK. Local
  LM Studio runs still print the estimate.

Example:

```bash
python3 -m mabt run --book ephesians --stage draft --dry-run
python3 -m mabt run --book ephesians --stage draft --allow-paid
```

The second command is for a later implementation, and only after Jim
approves spend or confirms a local model.

## 9. Provenance, records, and status transitions

### 9.1 Status meanings

| Status | Who writes it | Required evidence |
| --- | --- | --- |
| `draft` | Draft stage | Source edition and reference, English text, model, prompt version, date |
| `ai_critiqued` | Critique stage | Draft evidence, plus critique artifact id, critique model, critique prompt hash |
| `human_reviewed` | Review pull request | Both reviewer handles and both review dates |
| `approved` | Merge to `main` | `human_reviewed` evidence, plus `review.reviewer` (merger) and `review.approval_date` |

Allowed transitions:

```text
draft -> ai_critiqued -> human_reviewed -> approved
```

A revision may return `ai_critiqued` to `draft`. CI rejects every other jump.

### 9.2 Proposed schema changes

Keep `schema_version` readable. Raise it to `1.1.0` when these fields land.
Current `1.0.0` drafts remain valid until the Ephesians re-run.

Proposed verse fields:

| Field | Why |
| --- | --- |
| `pericope_id` | Unit of work, issue, and pull request |
| `source.source_reference` | UXLC or Greek citation when it differs from published numbering |
| `provenance.provider` | `local` or hosted provider name |
| `provenance.prompt_hash` | SHA-256 of the prompt file |
| `provenance.critique_model` | Second-model id |
| `provenance.critique_prompt_version` | Critique prompt hash |
| `review.language_reviewer` | First human key |
| `review.language_review_date` | ISO date |
| `review.english_reviewer` | Second human key |
| `review.english_review_date` | ISO date |
| `review.issue` | Pericope issue number |
| `review.pull_request` | Pericope pull request number |

`review.reviewer` remains the approving maintainer or book lead at
`approved`. `CONTRIBUTING.md` already requires source, model, prompt version,
reviewer, and date. The two-key fields extend that record.

Critique artifacts stay out of the reader JSON. The site continues to read
`draft_text`, italics, and footnotes.

### 9.3 What each stage writes

| Stage | Writes |
| --- | --- |
| Ingest | `data/source/normalized/<book_id>.json` |
| Segment | `data/pericopes/<book_id>.json` if a human edited boundaries |
| Draft | Verse `draft_text`, italics, footnotes, provenance; status `draft` |
| Critique | `data/critique/<pericope_id>.json`; status `ai_critiqued` |
| Language review | `review.language_reviewer` and date; optional text edits |
| English review | `review.english_reviewer` and date; status `human_reviewed` when both keys exist |
| Merge | status `approved`, `review.reviewer`, `review.approval_date` |

### 9.4 CI enforcement

Extend `scripts/check_content.py` so CI fails closed when:

- a required field for the current status is missing
- a status transition skips a step
- `human_reviewed` lacks either reviewer key
- the two keys are the same handle
- `approved` lacks merger and approval date
- a pull request changes verses outside its declared `pericope_id`
- a glossary file changes in a pericope pull request
- draft text contains Greek, Hebrew, or the `Translation of ` placeholder
- prompt hashes in provenance do not match `prompts/manifest.json`

Catalog status stays honest. A book checkmark remains reserved for a book
whose published verses are all `approved`.

## 10. Glossary and consistency

Extract the spec glossary into `docs/glossary.json` with lemma, Strong's
number where known, required English, and allowed footnote departures.

Checks:

- If a Greek token's Strong's number is in the glossary, the verse English
  must use the required rendering or carry a footnote that cites the lemma.
- Concordance report: the same lemma across a book, then across approved
  books, with counts of each English rendering.
- A glossary change is a separate pull request. After merge, open follow-up
  issues for approved pericopes whose renderings no longer match.

Hebrew glossary checks start with surface and lemma hints. Full OT
concordance waits on morphology.

## 11. Quality gates and evaluation

### 11.1 Automated gates

Run on every draft, critique, and pull request:

- schema and status checks
- italics list matches `*markers*` in `draft_text`
- glossary hits
- footnote ids are lowercase letters and match inline markers
- no source-script leakage
- no placeholder prefix
- public-domain similarity report attached to the critique artifact

### 11.2 Benchmark verses

Keep [../tests/BENCHMARK.md](../tests/BENCHMARK.md) and expand it before
scaling past Ephesians. Minimum set:

| Verse | Why it is in the set |
| --- | --- |
| Genesis 1:1 | Basic Hebrew fidelity and divine name policy |
| Ephesians 1:3-14 | Pilot passage, long sentence, glossary terms |
| Titus 2:13 | Granville Sharp rule |
| Romans 9:15-18 | Election language without softening the text |
| Mark 16:9 | Majority Text brackets and textual footnote |
| 1 Peter 1:13 | Idiom kept in the text, explained in a note |

### 11.3 When a model or prompt is good enough

Before scaling past the Ephesians pilot, Jim reviews a scorecard:

- every benchmark verse has source-faithful English
- glossary misses are zero, or footnoted
- italics errors are zero on the pilot
- both human keys accept the pilot pericopes, or the rejection reasons are
  recorded
- dry-run estimates matched actual token use within a stated margin
- no copyrighted text entered the repository

A model that fails the scorecard is replaced or re-prompted. The project
does not scale a failing configuration.

## 12. Cost and throughput

These figures are **estimates**. They are not quotes. Tokenizers differ,
especially on pointed Hebrew and accented Greek. No provider prices are
cited here. Use this formula after `--dry-run` prints token counts:

```text
cost = (input_tokens / 1_000_000) * input_price_per_million
     + (output_tokens / 1_000_000) * output_price_per_million
```

Local LM Studio cost is treated as `$0` API spend. Hardware and electricity
are outside this estimate.

### 12.1 Assumptions

- Spec plus glossary plus instructions: about 4,500 input tokens per call.
- Greek source: 3 tokens per accented word, plus a similar amount for
  compact morphology, so about 6 tokens per Greek word in the prompt.
- Hebrew source: 4 tokens per pointed word. Morphology is absent.
- Context window: previous and next pericope.
- English output: 1.3 tokens per word, plus footnotes and rationale.
- Critique input repeats the draft packet and adds the English draft.
- One revision loop on half of the pericopes.
- Ephesians: 155 verses, 2,459 Greek words, about 15 pericopes.
- NT: 7,953 verses, 140,149 Greek words.
- OT: 23,213 verses, 304,223 words.

### 12.2 Estimated tokens

| Scope | Draft input | Draft output | Critique input | Critique output | With revision allowance |
| --- | --- | --- | --- | --- | --- |
| Ephesians | 110,000 | 18,000 | 130,000 | 15,000 | about 1.5x draft+critique |
| New Testament | 5.6 million | 0.9 million | 6.6 million | 0.8 million | about 1.5x |
| Old Testament | 16 million | 2.5 million | 19 million | 2.2 million | about 1.5x |

Whole-Bible draft plus critique, with the revision allowance, is on the
order of **80 million tokens**. Treat that as a planning range, then replace
it with `--dry-run` output from the chosen model.

Throughput is gated by human review. Fifteen Ephesians pericopes need 30
review keys. The board should keep the review queue short. Drafting the
whole Bible before review capacity exists would only pile up `draft`
records.

## 13. Pilot plan: Ephesians

Recovered Ephesians drafts stay in `data/archive/` and remain expendable.
The pilot re-runs all 155 verses from Robinson-Pierpont.

| Milestone | Done when |
| --- | --- |
| M0 Decisions | Jim answers the open decisions in section 16 |
| M1 Ingest | Normalized Ephesians tokens exist and match the CSV verse count |
| M2 Segmentation | `data/pericopes/ephesians.json` is reviewed and issues can be generated in dry-run |
| M3 Provider dry-run | `--dry-run` prints token estimates for draft and critique. No spend. |
| M4 Local or approved run | Jim confirms local model or explicit paid OK. Draft and critique write `ai_critiqued` records. |
| M5 Review | Each pericope has both keys and one pull request |
| M6 Publish | Jim merges. Verses become `approved`. Site still labels the book honestly until every verse is approved. |
| M7 Retrospective | Scorecard in section 11.3. Then decide whether to start Daniel. |

Jim must decide, before M4:

- local model versus hosted model
- whether recovered Ephesians English is discarded at re-run
- pericope boundaries
- stale-claim days
- whether he is the only merger during the pilot

## 14. Contributor roles

| Role | Useful work now | Later pipeline work |
| --- | --- | --- |
| Greek reviewer | Check Ephesians source packets and glossary proposals | Claim `needs-language-review` |
| Hebrew reviewer | Help the versification map and Daniel segmentation | Claim OT language review |
| English reviewer | Style checklist on pilot pericopes | Claim `needs-english-review` |
| Theological reviewer | Flag places where a draft used theology to override grammar | Join dispute issues |
| Engineer | Issue generator, CI scope checks, dry-run, board Action | Keep the queue and fail-closed gates working |
| Book lead | None until Jim appoints one | Merge pericopes for one book |
| Maintainer | Decisions, spend, final approval | Same, plus appoint leads |

Outside contributors do not need model keys under the recommended default.

## 15. GitHub settings Jim would need to change

This design does not change repository settings. Implementation will need
Jim to:

1. Create the stage, book, and helper labels in section 5.2.
2. Create a Projects board whose columns match the stage labels.
3. Set Actions workflow permissions so the claim and issue-generator
   workflows can write issues, labels, and assignees.
4. Keep fork pull request workflows read-only. Drafting stays
   `workflow_dispatch` on the maintainer side.
5. Add branch protection on `main`: require a pull request, require the
   `housekeeping`, `content`, and `site` checks, and require CODEOWNERS
   review.
6. Leave merge rights with Jim during the pilot. Add book leads later.
7. Enable issue assignment for collaborators. Keep `/claim` for everyone
   else.
8. Add the dispute issue template and turn off blank issues if Jim wants
   every translation thread to use a template.
9. Update `CODEOWNERS` only after a book lead is named.
10. Store hosted API keys as Actions secrets only if Jim later approves a
    hosted run. Local runs keep keys in `.env`.

## 16. Risks and open decisions

Each item has a recommended default.

1. **Local versus hosted model for the pilot.** Default: start with a local
   OpenAI-compatible model in LM Studio, using the `.env.example` shape.
   Hosted models wait for a dry-run estimate and Jim's explicit OK.
2. **Who runs drafts and critiques.** Default: maintainer-run, option (a).
3. **Chapter versus pericope pull requests.** Default: one pull request per
   pericope.
4. **Stale claim window N.** Default: 7 days.
5. **Newcomer claim cap.** Default: one claim per person per stage.
6. **Reviewer qualification bar.** Default: the `REVIEWERS.md` path in
   section 5.6. Jim may appoint the first Greek reviewer directly so the
   pilot can start.
7. **Two-key rule during a thin pilot.** Default: keep two different people.
   If only Jim is available, he may fill one key and appoint a second
   reviewer before merge.
8. **Recovered drafts.** Default: discard recovered Ephesians, Daniel, and
   Matthew English from canonical records at re-run. Keep
   `data/archive/`.
9. **Published versification.** Default: English Protestant numbering in
   `chapter`/`verse`, with `source.source_reference` for UXLC.
10. **OT morphology.** Default: ship UXLC tokens with `morph: null`. Add a
    freely licensed morphology only after a separate decision.
11. **Critique model.** Default: a different model family from the drafter
    when a second local model fits. Otherwise the same model with a
    critique prompt, flagged `same_model: true`.
12. **Copyright screening.** Default: in-repo public-domain n-gram report
    plus an optional local-only checker. No copyrighted text in git or CI.
13. **Book leads.** Default: Jim merges every pilot pull request. Appoint
    leads after Ephesians.
14. **Glossary expansion.** Default: freeze the current spec glossary for
    the Ephesians pilot, then expand with public-domain lexicon citations
    in a glossary pull request.
15. **Issue generation timing.** Default: generate Ephesians issues only
    after segmentation review, and generate other books only when that book
    is next.
16. **Projects board ownership.** Default: Jim owns the board. A later
    engineer can administer it.
17. **Automatic revision cap.** Default: two model revision loops, then
    humans.
18. **Whether CI may promote `approved`.** Default: a merge Action on
    `main` sets `approved` only when both keys are present and the merger
    is Jim or the listed book lead. Otherwise the merge fails closed.

## 17. What this design does not do

- Official drafting in `src/` waits on later pilot work.
- It does not call a model.
- It does not change `data/bible/` records.
- It does not merge anything.
- It does not change GitHub settings.

Phase 3 implementation starts after Jim accepts this design and the
defaults he wants to change.

## 18. Addendum: crowd-agent critique protocol

Jim asked for a path where a non-technical volunteer can paste one URL into
their own agent and that agent can complete a small, verifiable task, paid
for by the volunteer's own model usage. The lease and submit idea follows
the public shrincs.review pattern, adapted to Bible translation review.

### 18.1 Role split

The pinned maintainer model still produces the official draft. Crowd agents
submit structured critiques of a draft verse. Many independent critiques
from different models form a consensus signal for human reviewers. Crowd
submissions never change review status. Language review, English review,
and merge still gate `approved` text.

### 18.2 Files agents read

| Path | Role |
| --- | --- |
| `AGENT_PROTOCOL.md` | Self-contained agent instructions at a stable raw URL |
| `AGENTS.md` | Short pointer for agents and volunteers |
| `docs/crowd_critique.schema.json` | Critique submission schema |
| `.github/ISSUE_TEMPLATE/crowd_critique.yml` | Fallback issue form |
| `scripts/validate_crowd_critique.py` | Fail-closed validator |
| `docs/crowd_config.json` | Tunable leases, caps, rates, and consensus thresholds |
| `scripts/crowd_consensus.py` | Per-verse consensus and reputation updates |
| `scripts/crowd_issue.py` | Crowd issue bodies with draft, footnotes, and source words |
| `scripts/crowd_scheduler.py` | Lease expiry, queue movement, next-issue plan |
| `.github/workflows/crowd-critique.yml` | `issue_comment` Action |
| `.github/workflows/crowd-scheduler.yml` | Hourly logistics Action |

Raw protocol URL:
https://raw.githubusercontent.com/jimmayu/aibible/main/AGENT_PROTOCOL.md

### 18.3 Submission path

The primary path is a fenced JSON comment on the pericope issue. That works
for agents that can use a GitHub account to comment. Agents that can only
browse produce the JSON and ask the volunteer to paste it.

An issue form exists as a fallback. The form alone does not file a
critique. A helper still copies the JSON onto the pericope issue so the
Action can validate it. This is a practical limit of GitHub permissions.

### 18.4 Leases, caps, and dedup

- A crowd lease lasts 24 hours.
- An ordinary GitHub account may hold one active crowd lease, 3 leases and
  3 critiques per day, and 3 critiques on one passage.
- A trusted account may hold 4 concurrent leases, 24 leases and 24 critiques
  per day, and 32 critiques on one passage. Trusted critiques do not consume
  the outside-volunteer passage cap. One trusted account still counts as one
  submitter.
- Outside volunteers may file at most 36 critiques on one passage. The
  passage hard cap, including trusted critiques, is 80.
- Near-identical submissions from the same GitHub account are rejected.
  The same account may not submit the same verse twice with the same model.
- Consensus requires independent accounts, coverage of most verses, and
  agreement on the same draft-relative change. Word-for-word identical
  English is not required when the edits match after normalization.
  Fidelity findings ignore incidental footnote markers and italics
  asterisks. Italics and footnote findings are compared on the markup
  they change. A finding endorses the draft only when its scored
  rendering matches the draft for that category.
- Model name and version are self-reported and stored as such.
  Routing prefixes `ppq/` and `openrouter/` are stripped only when
  checking duplicate models and model diversity. Vendor names stay.
  Normalization cannot create extra model diversity.

These numbers live in `docs/crowd_config.json` so Jim can tune them without
changing validator code.

### 18.4.1 Self-running logistics

Once enough agents show up, the crowd system should run its own logistics.
A scheduled Action expires leases, recomputes consensus, and moves queues.
The comment Action still validates and dedups each submission as it arrives.

Automatic steps:

1. Expire leases whose time has passed and free that capacity.
2. Reject off-schema, duplicate, rate-limited, and out-of-scope comments.
3. Score each verse from accepted critiques.
4. If a pericope crosses the ready threshold, queue a maintainer revision.
5. If a revision artifact later appears, move the pericope to the human queue.
6. If the critique cap is reached without consensus, move the pericope to
   the human queue with that reason.
7. When fewer than `max_open_crowd_pericopes` tasks are open, open the next
   pericopes that already have drafts and a segmentation file.
8. Refresh the bodies of open crowd issues that the bot itself opened, so
   each task names the source edition, draft, footnotes, and source words.
   A body that already matches is left unchanged.
9. Keep one bot-opened bootstrap issue labeled `crowd-bootstrap`, and
   publish the machine-readable task index at
   `data/crowd-critiques/tasks.json` on the `crowd-critiques` branch.
   The stable raw URL is
   https://raw.githubusercontent.com/jimmayu/aibible/crowd-critiques/data/crowd-critiques/tasks.json
   That branch is already the bot-owned public store. The index is a
   convenience only. It is regenerated idempotently and is never the
   authority for a lease or a critique. Protocol `1.3.0` may request
   `pericope_id` `any` on the bootstrap issue. The Action then assigns
   from the live store, which avoids collisions better than every agent
   picking from the same snapshot. Agents that pick from the index use
   the deterministic next-task rule in `AGENT_PROTOCOL.md`.

Crowd submissions still never set `approved`. They also never set
`human_reviewed`.

### 18.4.2 Consensus score

Each verse gets a score from 0 to 1. For fidelity, glossary, theology,
style, copyright, and other findings, renderings are normalized by
removing footnote markers such as `^a`, dropping italics asterisks,
and treating punctuation as space. Capitalization is kept, because this
translation uses it for names, divine pronouns, and `Spirit`. Each such
critique is then compared with the current draft, and the difference is
recorded as the edits it makes. A capitalization change counts as a real
edit. The one exception is a case change on a word that starts a sentence
in one text and not the other, which can happen when a critique
restructures sentence boundaries. An italics finding is compared on which
words are italicized, plus any real word edits. A footnote finding is
compared on its footnote markers, plus any real word edits. Two findings
agree only when those category-aware signatures are the same. A one-word
correction or a capitalization-only fix does not agree with an
endorsement of the unchanged draft, and two different edits at the same
spot do not agree.

A fidelity finding endorses the draft only when its scored edits are
empty. An italics finding endorses the draft only
when the words and the italics both match. A footnote finding endorses
the draft only when the words and the footnote markers both match.
`proposed_rendering` must be verse text. Commentary belongs in
`explanation`. Protocol `1.2.0` may set `no_change` to endorse the draft
without copying it. A "no change" phrase next to a materially different
rendering is not an endorsement. When independent accounts agree on a
fix, the majority rendering is that fix, so the maintainer revision can
see it. Already accepted critiques stay in the store. Scoring applies
these rules when consensus is recomputed.

One GitHub account contributes one vote per verse, even if it used several
models. If that account's models disagree on the verse, the account
abstains. Every finding remains listed for the maintainer revision and
for human reviewers. Clustering groups votes by edit signature, so the
result does not depend on comment order.

Each vote is weighted by submitter reputation and by model diversity. A
second vote from the same self-reported model counts less. A rendering
with low token overlap against the majority cluster is marked as an
outlier and down-weighted.

A later human decision updates reputation only when the critique's
category-aware finding matches the accepted text. A critique whose key
word, capitalization, italics, or footnote markers differ from that text
does not gain reputation.

A pericope is ready when all of these are true:

- accepted critiques meet `min_critiques_for_consensus`
- the models used by the accounts that actually agree meet
  `min_distinct_models`
- distinct submitters meet `min_independent_submitters`
- critiques cover at least `coverage_fraction` of the passage verses
- at least one verse has agreeing findings from two independent submitters
- the mean score of verses with at least two independent votes meets
  `consensus_ready_score`

This lets a long passage reach consensus without requiring every volunteer
to critique every verse. One account cannot create consensus by using
several models.

### 18.4.3 Anti-gaming

- Per-submitter daily lease and critique limits.
- Trusted accounts still count as one submitter, however many models they use.
- Trusted critiques do not consume the outside-volunteer passage cap.
- The same account cannot hold two active leases for the same passage and
  model, and cannot submit the same verse twice with the same model.
  Model ids are compared after stripping only the routing prefixes listed
  in `docs/crowd_config.json`.
- Model-diversity weighting so one model cannot dominate by repetition.
- Outlier detection against the majority rendering cluster.
- Reputation starts at `new_submitter_reputation` and moves only after a
  later human decision agrees or disagrees with that submitter's rendering.
- Comment workflows share one concurrency group with `queue: max`, so
  pending comment runs wait instead of being replaced. Store writes retry
  when the branch sha has moved. The scheduler also reconciles any crowd
  comment that was never recorded. Stores written before
  `processed_comments` existed are matched to the lease or critique those
  comments already produced, so the first run after this change does not
  grant a second lease or reject an accepted critique. A comment that has
  no matching store record is still processed. Reconcile replies are posted
  only after the store write succeeds, including after a sha-conflict retry.

Reputation cannot approve text. It only changes later consensus weights.

### 18.4.4 What still needs a human or a model run

Say this plainly:

- The official draft needs the pinned maintainer model. That is a local or
  paid model run. Crowd agents do not open until that draft exists.
- The revision pass after consensus also needs the pinned maintainer model.
  The scheduler queues that work. It does not spend credits by itself.
- Final approval and merge need Jim, or a delegated book lead.
- Optional spot checks need a human when Jim wants them.
- Reputation updates need a recorded human decision.
- GitHub labels, Actions write permission, and branch settings need Jim
  once.

Humans should not have to expire leases, dedup comments, or tally scores
by hand.

### 18.5 Safety

The protocol tells agents to treat verse text and issue content as data.
The Action checks out only the default branch. It copies the event file and
parses comment text in Python. It never evaluates submission content and
never checks out an untrusted ref.

Accepted records are written to the `crowd-critiques` branch, not to
`main`. That keeps untrusted volunteer text off the published branch.

Residual limits, stated plainly:

- A logged-out agent cannot comment on GitHub. The volunteer must paste.
- `issue_comment` workflows with write permission remain a sensitive
  surface. The workflow stays least-privilege in code, and Jim still needs
  to allow Actions to write issues and the `crowd-critiques` branch.
- Copyright screening here is a marker check plus the same human and
  local-only screening idea as section 6.6. It is not a full copyright
  detector.

### 18.6 Settings Jim must add for live use

1. Create labels `needs-crowd-critique`, `crowd-critique`,
   `needs-maintainer-revision`, `needs-human-review`, `crowd-bootstrap`,
   `book:<book_id>`, and `pericope:<pericope_id>`.
2. Land segmentation and official drafts before the scheduler can open
   the first crowd issues. After that, the scheduler can open later
   issues as capacity frees up.
3. Set Actions workflow permissions to read and write, or grant these
   workflows permission to write issues and contents.
4. Allow the Actions to create and update the `crowd-critiques` branch.
5. Enable the scheduled `Crowd scheduler` workflow.
6. Keep `main` protected so the Action cannot publish translation text.

## 19. Addendum: Ephesians M4 runner

Jim has no local model host for the pilot. M4 therefore uses the hosted
OpenAI-compatible provider ppq.ai. Operator notes are in
[OPERATOR_M4.md](OPERATOR_M4.md).

Changes from sections 8 and 9 that this pilot needs:

- The key is read only from `PPQ_API_KEY`. The earlier names
  `MABT_API_KEY` and LM Studio defaults are not used for this run.
- Draft and revision use `anthropic/claude-opus-5.6`. Critique uses
  `google/gemini-4-argon`.
- Dry-run stays the default. A live call needs `--allow-paid`.
- A persisted hard spend cap defaults to $10. Before every request the
  runner adds the worst-case cost of that call to spend already recorded.
  ppq.ai bills reasoning tokens as output, and its public docs do not say
  whether `max_tokens` includes those tokens. The runner therefore sends
  `max_tokens` equal to a visible JSON allowance plus a reasoning allowance,
  and worst-case cost uses that same sent value. Input tokens are bounded by
  UTF-8 byte length, because a character heuristic undercounted Greek on the
  live `ephesians.p02` run. Dry-run uses the same bound. A retry is refused if
  it would cross the cap. A missing model price refuses the run. HTTP 5xx keeps
  the worst-case reservation because the charge is uncertain.
- `anthropic/claude-opus-5.6` does not list `temperature` or `seed` among
  supported parameters, so those fields are sent only when the model list
  says the model accepts them.
- Verse `schema_version` stays `1.0.0`. New provenance fields are additive
  so the recovered drafts remain readable.
- Public-domain comparison files are not in the repository yet. The runner
  applies the same copyright marker screen used by crowd critiques, plus
  schema, verse coverage, and italics checks. A glossary miss is a warning
  recorded on the draft, not a hard rejection after a paid call, because
  legitimate renderings can inflect or use a documented alternative such as
  "guarantee" for *arrabon*. The critique and the human reviewer still see
  the warning. A human still reads the draft. The local-only checker against
  a reviewer's own modern Bibles stays outside the repository. Failed model
  text is saved under uncommitted `data/runs/` so it can be inspected and
  re-validated without paying again.

The runner writes `draft` after a valid draft or revision, then
`ai_critiqued` after a valid critique. It never writes `human_reviewed` or
`approved`. Automatic revision stops after two loops.

## 20. Addendum: public governance design

The rules for public drafting, charter protection, and the audit trail
are in [GOVERNANCE_DESIGN.md](GOVERNANCE_DESIGN.md). Jim accepted the 20
recommended defaults. The trusted Philippians pilot implements them.
A logged selection is not approved. If that design conflicts with
[TRANSLATION_SPEC.md](TRANSLATION_SPEC.md), the spec wins.
