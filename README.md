# Modern AI Bible Translation (MABT)

MABT is an open-licensed, essentially literal English Bible translation from
the original languages. Drafts are produced with AI assistance. Humans review
and approve the text on GitHub before it is treated as published.

This project stays **confessionally Reformed**. The Reformed lens is
subordinate to grammatical-historical exegesis: the text is never altered to
fit a theological grid. See [PHILOSOPHY.md](PHILOSOPHY.md) and
[docs/TRANSLATION_SPEC.md](docs/TRANSLATION_SPEC.md).

## Why this exists

Most modern English Bibles are copyrighted. Readers, churches, and software
authors often cannot freely copy, adapt, or redistribute the text. MABT
translates from public-domain Hebrew and Greek sources, publishes the English
under CC0, and keeps the review trail in the open.

- **Old Testament source:** Masoretic Hebrew, Unicode/XML Leningrad Codex
  (UXLC) from [tanach.us](https://tanach.us/).
- **New Testament source:** Robinson-Pierpont Byzantine Majority Greek from
  [byztxt/byzantine-majority-text](https://github.com/byztxt/byzantine-majority-text).
- **Method:** AI drafts, second-pass critique, then human review. The binding
  rules are in [docs/TRANSLATION_SPEC.md](docs/TRANSLATION_SPEC.md).

## Current status

The translation is incomplete. No book is approved.

| Book | Status |
| --- | --- |
| Ephesians | Unreviewed AI draft. All 155 verses have been AI-critiqued and await human review. Not approved. |
| Daniel | Unreviewed draft recovered from earlier rendered HTML. The recovered numbering is mixed. Daniel will be retranslated. |
| Matthew 1 | Unreviewed draft migrated from legacy verified JSON. |
| Matthew 2-28 | Not yet translated. The site shows a notice. Placeholder Greek is not published. |
| All other books | Not started. |

Canonical verse records live in `data/bible/` and follow
[docs/DATA_SCHEMA.md](docs/DATA_SCHEMA.md). Repository shape is described in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

The pipeline can ingest Ephesians from the pinned Byzantine submodule, check
pericope segmentation, and dry-run or run the M4 draft, critique, and
revision steps. Dry-run is the default. See [src/README.md](src/README.md),
[docs/OPERATOR_M4.md](docs/OPERATOR_M4.md), and [ROADMAP.md](ROADMAP.md).

Crowd agents can help with structured draft critiques. Paste this one
line into an agent:

Read https://raw.githubusercontent.com/jimmayu/aibible/main/AGENT_PROTOCOL.md and follow it. Fetch https://raw.githubusercontent.com/jimmayu/aibible/crowd-critiques/data/crowd-critiques/tasks.json. Request a lease, complete the assigned task, and stop.

The protocol is [AGENT_PROTOCOL.md](AGENT_PROTOCOL.md). The task index is
a convenience published on the `crowd-critiques` branch. GitHub Actions
still validate every lease and critique. See also [AGENTS.md](AGENTS.md).
Until the scheduler publishes the index after this change lands, agents
can still use the open `needs-crowd-critique` issues.

Public governance defaults from
[docs/GOVERNANCE_DESIGN.md](docs/GOVERNANCE_DESIGN.md) are implemented for
the trusted Philippians drafting pilot. Crowd drafts are candidates.
A logged selection is not approved. Charter files are listed in
[docs/CHARTER.md](docs/CHARTER.md). GitHub settings Jim must apply by hand
are in [docs/GITHUB_SETTINGS.md](docs/GITHUB_SETTINGS.md). Verify the audit
chain with `python3 scripts/verify_audit.py`.

## View the site locally

Install [Hugo 0.122.0](https://gohugo.io/installation/), then:

```bash
cd website
hugo --minify
python3 -m http.server -d public
```

Then open [http://localhost:8000/](http://localhost:8000/).

## Clone

The Greek source is a git submodule. Clone with submodules:

```bash
git clone --recurse-submodules https://github.com/jimmayu/aibible.git
cd aibible
```

If the submodule directory is empty:

```bash
git submodule update --init --recursive
```

## Checks

```bash
python3 scripts/check_content.py
python3 -m unittest discover -s tests
```

## Repository layout

| Path | Contents |
| --- | --- |
| `README.md`, `PHILOSOPHY.md`, `ROADMAP.md`, `CONTRIBUTING.md`, `AGENTS.md`, `AGENT_PROTOCOL.md` | Project overview, translation philosophy, public roadmap, contributor guide, and crowd-agent protocol |
| `docs/TRANSLATION_SPEC.md` | Binding translation rules |
| `docs/DATA_SCHEMA.md` | Canonical verse JSON schema |
| `docs/ARCHITECTURE.md` | Data, site, and CI layout |
| `docs/METHODOLOGY.md` | Lessons from earlier Ephesians, Daniel, and Matthew work |
| `docs/GOVERNANCE_DESIGN.md` | Public governance, crowd drafting, and audit design |
| `docs/CHARTER.md` | Charter file list and workflow write limits |
| `docs/GITHUB_SETTINGS.md` | GitHub settings Jim must apply by hand |
| `docs/LOCKED_TERMS.json` | Locked renderings that escalate to the maintainer |
| `data/source/source-texts/` | UXLC Hebrew XML and the Byzantine Majority Text submodule |
| `data/bible/` | Canonical catalog and verse records |
| `data/archive/` | Legacy JSON and rendered HTML used for recovery |
| `scripts/` | Recovery, migration, and fail-closed content checks |
| `src/` | Placeholder for the pipeline being rebuilt |
| `website/` | Hugo source for the reader |
| `LICENSE`, `LICENSE-CONTENT`, `LICENSE-DATA.md` | License split and third-party source terms |

## Tool versions

| Tool | Version used here |
| --- | --- |
| Python | 3 (CI and local checks use `python3`) |
| Hugo | 0.122.0 |

## License

- **Code** is under the MIT License. See [LICENSE](LICENSE).
- **Translation text and content** are dedicated under CC0 1.0 Universal. See
  [LICENSE-CONTENT](LICENSE-CONTENT).
- **Hebrew and Greek source texts** keep their original terms. See
  [LICENSE-DATA.md](LICENSE-DATA.md).

Do not add NA28, UBS, BHS, or copyrighted modern English translations.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.
Translation work needs a human review record and maintainer approval.
Jim Rosick ([@jimmayu](https://github.com/jimmayu)) is the sole maintainer
and final approver. See [MAINTAINERS.md](MAINTAINERS.md).

Report translation problems with the
[translation issue template](https://github.com/jimmayu/aibible/issues/new?template=translation_issue.yml).
