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

The translation is incomplete. The book selector on the site currently marks
Daniel, Matthew, and Ephesians with a checkmark. That mark means a page
exists. It does not mean the book is a finished, reviewed translation.

| Book | Status |
| --- | --- |
| Ephesians 1-2 | Reviewed draft. Verified JSON in `data/ephesians_ch1_verified.json` and `data/ephesians_ch2_verified.json` (45 verses). These chapters are on the site. |
| Ephesians 3-6 | English draft appears on the site. There is no verified JSON for these chapters. Treat them as unreviewed. |
| Daniel | Draft HTML only, in `website/public/books/daniel/`. There is no source JSON in `data/`. |
| Matthew | Chapter 1 is English (`data/matthew_ch1_verified.json` and `data/bible/matthew.json`). Chapters 2-28 in that JSON and on the site are placeholders still in Greek. |
| All other books | Not started. |

The old Python pipeline was removed. `src/` is a placeholder while a new
pipeline is built. See [src/README.md](src/README.md) and [ROADMAP.md](ROADMAP.md).

## View the site locally

The committed files in `website/public/` can be served as a static site:

```bash
python3 -m http.server -d website/public
```

Then open [http://localhost:8000/](http://localhost:8000/). The home page
redirects to Ephesians.

The website source cannot be rebuilt yet. There is no Hugo config, and
`npm start` / `npm run build` in `website/` will fail until that is restored.
Hugo 0.122.0 is the version that produced the current `website/public/` files.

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

## Repository layout

| Path | Contents |
| --- | --- |
| `README.md`, `PHILOSOPHY.md`, `ROADMAP.md`, `CONTRIBUTING.md` | Project overview, translation philosophy, public roadmap, and contributor guide |
| `docs/TRANSLATION_SPEC.md` | Binding translation rules |
| `docs/METHODOLOGY.md` | Lessons from earlier Ephesians, Daniel, and Matthew work |
| `data/source/source-texts/` | UXLC Hebrew XML and the Byzantine Majority Text submodule |
| `data/` | Verified translation JSON, Matthew book JSON, and older pipeline output |
| `src/` | Placeholder for the pipeline being rebuilt |
| `website/public/` | Static site that can be served today |
| `website/` | Partial Hugo/Tailwind source. Layouts and content are incomplete |
| `LICENSE`, `LICENSE-CONTENT`, `LICENSE-DATA.md` | License split and third-party source terms |

## Tool versions

| Tool | Version used here |
| --- | --- |
| Node.js | 22 (CI installs Node 22) |
| Python | 3 (CI and local serving use `python3`) |
| Hugo | 0.122.0 produced the committed site. Rebuilds are blocked until a Hugo config exists |

Website CSS tooling lives in `website/package.json`. CI runs `npm ci` and
`npm run build:css` in `website/`.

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
