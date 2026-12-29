# Contributing to MABT

Thank you for helping with the Modern AI Bible Translation (MABT). This guide
covers setup, translation review, sign-off, and how to report problems.

This project stays **confessionally Reformed**. The Reformed lens is
subordinate to grammatical-historical exegesis. Contributions must follow
[docs/TRANSLATION_SPEC.md](docs/TRANSLATION_SPEC.md) and [PHILOSOPHY.md](PHILOSOPHY.md).
The text is never altered to fit a theological grid.

Jim Rosick ([@jimmayu](https://github.com/jimmayu)) is the sole maintainer and
final approver. See [MAINTAINERS.md](MAINTAINERS.md).

## Setup

1. Install Git, Python 3, and Hugo 0.122.0.
2. Clone with submodules:

   ```bash
   git clone --recurse-submodules https://github.com/jimmayu/aibible.git
   cd aibible
   ```

   If you already cloned without submodules:

   ```bash
   git submodule update --init --recursive
   ```

3. Build and view the site:

   ```bash
   cd website
   hugo --minify
   python3 -m http.server -d public
   ```

   Then open [http://localhost:8000/](http://localhost:8000/).

4. Run the content checks:

   ```bash
   python3 scripts/check_content.py
   python3 -m unittest discover -s tests
   ```

Canonical translation records live in `data/bible/` and must follow
[docs/DATA_SCHEMA.md](docs/DATA_SCHEMA.md). The translation pipeline in `src/`
is being rebuilt. Historical scripts remain in git history.

Crowd agents that submit draft critiques must follow
[AGENT_PROTOCOL.md](AGENT_PROTOCOL.md). Those critiques never change review
status.

The maintainer M4 runner is documented in
[docs/OPERATOR_M4.md](docs/OPERATOR_M4.md). Dry-run is the default. A live
run needs `PPQ_API_KEY` on the operator machine and `--allow-paid`.

## How translation review works

Published verses follow this path:

1. **Draft.** Produce a pericope-level English draft from the UXLC Hebrew or
   the Robinson-Pierpont Greek. Follow the spec: essentially literal wording,
   italics for supplied words, glossary terms, and footnotes where required.
   AI may help draft. Record the model and prompt version.
2. **Critique.** Check the draft against the source text, the spec, and
   copyright similarity. A second model may assist. The critique does not
   approve the verse.
3. **Human review.** A human reviewer reads the source, the draft, the
   footnotes, and the rationale. The reviewer accepts, revises, or rejects
   each verse.
4. **Approval via pull request.** Open a pull request with the verse data and
   the review record. The maintainer reviews the PR. Merge is the publication
   step.

Do not present placeholder Greek, unreviewed drafts, or HTML-only pages as
finished translation.

## Review record

Every published verse needs a human review record with:

| Field | What to record |
| --- | --- |
| Source edition | UXLC and/or Robinson-Pierpont, plus book, chapter, and verse |
| Model | The model that produced the draft, or `human` if there was no model |
| Prompt version | The prompt or spec revision used for the draft |
| Reviewer | The GitHub handle of the human reviewer |
| Date | ISO date of the human review (`YYYY-MM-DD`) |

These fields map to `source`, `provenance`, and `review` in
[docs/DATA_SCHEMA.md](docs/DATA_SCHEMA.md). A verse is `approved` only after
maintainer approval. A pull request that adds or changes published translation
text without these fields will not be merged.

## Style

- Follow [docs/TRANSLATION_SPEC.md](docs/TRANSLATION_SPEC.md).
- Translate from the project source texts only.
- Italicize supplied words.
- Keep glossary terms consistent.
- Put alternatives, variants, and idiom explanations in footnotes.
- Write formal, readable modern English for educated adult readers.
- Keep a reverent tone in issues, reviews, and commit messages.

Documentation prose in this repository uses periods, commas, and parentheses
in place of em dashes.

## Copyright

- Code is MIT. See [LICENSE](LICENSE).
- Translation text and content are CC0 1.0. See [LICENSE-CONTENT](LICENSE-CONTENT).
- Source texts keep their original terms. See [LICENSE-DATA.md](LICENSE-DATA.md).

Do not copy copyrighted modern English translations. Do not add NA28, UBS,
BHS, or other copyrighted critical texts. Public-domain commentaries may be
cited.

## Developer Certificate of Origin

All commits must include a Developer Certificate of Origin sign-off:

```bash
git commit -s
```

That adds a `Signed-off-by` line certifying that you have the right to submit
the contribution under the project's licenses. See
https://developercertificate.org/.

## How to report a translation issue

Use the translation issue template:

https://github.com/jimmayu/aibible/issues/new?template=translation_issue.yml

Include the verse reference, the source text (UXLC or Robinson-Pierpont), a
citation of the Hebrew or Greek wording, the current MABT rendering if it
exists, and a grammatical or textual rationale. Do not paste copyrighted
modern translations.

For site or tooling bugs, use the bug report template. For security issues,
follow [SECURITY.md](SECURITY.md) and do not open a public issue.

## Workflow

1. Fork the repository and clone with `--recurse-submodules`.
2. Create a branch for your change.
3. Sign off your commits with `git commit -s`.
4. Open a pull request using the pull request template.
5. Wait for human review. Translation PRs need the review record above.

## Code of Conduct

This project follows the Contributor Covenant. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
