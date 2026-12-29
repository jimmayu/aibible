# License map and third-party source texts

This repository uses a split license. `LICENSE` is the MIT license for code.
`LICENSE-CONTENT` is the CC0 1.0 Universal dedication for MABT translation
text and content.

## Which paths fall under which license

| License | Paths |
| --- | --- |
| **MIT** (`LICENSE`) | Source code, website tooling, layouts, scripts, styles, configuration, CI workflows, and project documentation that is not translation text. Includes `src/`, `mabt/`, `prompts/`, `scripts/`, `website/layouts/`, `website/static/`, `website/hugo.toml`, `.github/`, `tests/`, `website/content/about/`, `data/glossary.json`, `data/pericopes/`, and repository documentation such as `README.md`, `CONTRIBUTING.md`, `PHILOSOPHY.md`, `ROADMAP.md`, `MAINTAINERS.md`, `AGENTS.md`, `AGENT_PROTOCOL.md`, and `docs/` except where those files quote translation text. |
| **CC0 1.0** (`LICENSE-CONTENT`) | MABT translation text, footnotes, and published translation content. Includes `data/bible/`, `data/archive/`, `website/content/books/`, and generated translation pages built from those records. |
| **Third-party terms** (this file) | Hebrew and Greek source texts under `data/source/source-texts/`, and normalized source tokens under `data/source/normalized/` derived from those texts. Those files keep their original terms and are not relicensed as MABT code or translation content. |

If a file mixes code and translation text, the translation text remains CC0
and the surrounding code remains MIT.

## Hebrew source: Unicode/XML Leningrad Codex (UXLC)

The Old Testament source is the Masoretic Hebrew text from tanach.us, stored
as XML under `data/source/source-texts/tanach/Books/`.

The copy in this repository is **Unicode/XML Leningrad Codex: UXLC 2.4 (27.5),
Tanach.us Inc., West Redding, CT, USA, Oct 2025**.

Tanach.us states that all biblical Hebrew text, in any format, may be viewed
or copied without restriction. Citation of the Tanach.us site as the source
of the text is appreciated. This text is **not** the Westminster Leningrad
Codex (WLC) and must not be represented as such.

Tanach.us site look-and-feel files, including `License.html`, `Pages/`,
`Images/`, and fonts, are copyrighted by Tanach.us Inc. and require written
permission. Those files are not part of this repository.

Required or appreciated attribution:

> Unicode/XML Leningrad Codex: UXLC 2.4 (27.5), Tanach.us Inc., West Redding, CT, USA, Oct 2025.

Source: https://tanach.us/

## Greek source: Robinson-Pierpont Byzantine Majority Text

The New Testament source is the Robinson-Pierpont Byzantine Majority Text
from https://github.com/byztxt/byzantine-majority-text, vendored as a git
submodule at `data/source/source-texts/byzantine-majority-text` and pinned to
commit `27a45ff1b7be6c17ccbfeac414f3f55732ae8e28`.

The upstream repository states that its code and textual contents are in the
public domain and applies CC0 1.0 Universal. The Robinson-Pierpont Greek text
is treated here as public domain.

Clone with submodules:

```bash
git clone --recurse-submodules https://github.com/jimmayu/aibible.git
```

If the submodule directory is empty after a clone:

```bash
git submodule update --init --recursive
```

## Texts that must never be added

Do **not** add copyrighted critical editions or modern translations to this
repository, including but not limited to:

- Nestle-Aland / NA28 or any later Nestle-Aland edition
- United Bible Societies Greek New Testament (UBS4, UBS5, or later)
- Biblia Hebraica Stuttgartensia (BHS) or Biblia Hebraica Quinta (BHQ)
- Copyrighted modern English translations (for example ESV, NIV, NASB, CSB, NLT, NET, NRSV, and similar)

Public-domain source texts and public-domain historical commentaries may be
cited. Copyrighted translation wording must not be copied into MABT drafts,
footnotes, issues, or pull requests.
