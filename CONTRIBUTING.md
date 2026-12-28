# Contributing to MABT

Thank you for your interest in contributing to the Modern AI Bible Translation
(MABT) project. We welcome contributions that help us fulfill our goal of a
faithful, essentially literal translation of the Bible.

This project stays confessionally Reformed. Contributions should be consistent
with that scope and with `docs/TRANSLATION_SPEC.md`.

## How to Contribute

- **Translation verification**: Review existing book translations against the
  original Greek and Hebrew source texts.
- **Translation drafts**: Propose new or revised translation text. Every
  translation pull request requires human review before it can be accepted.
- **Documentation**: Help clarify the translation methodology and technical
  glossary in `docs/`.
- **Benchmarking**: Help design better test cases for evaluating future
  translation models.
- **Tooling**: The translation pipeline in `src/` is being rebuilt. Historical
  scripts remain in git history.

## License

- Code is licensed under the MIT License. See `LICENSE`.
- MABT translation text and content are dedicated under CC0 1.0. See
  `LICENSE-CONTENT`.
- Third-party source texts keep their original terms. See `LICENSE-DATA.md`.

Do not add NA28, UBS, BHS, or copyrighted modern English translations.

## Developer Certificate of Origin

All commits must include a Developer Certificate of Origin sign-off:

```bash
git commit -s
```

That adds a `Signed-off-by` line certifying that you have the right to submit
the contribution under the project's licenses. See
https://developercertificate.org/.

## Code of Conduct

This project follows the Contributor Covenant. See `CODE_OF_CONDUCT.md`.
Please also maintain a reverent and respectful tone consistent with the nature
of the text being translated.

## Workflow

1. Fork the repository and clone with submodules:
   `git clone --recurse-submodules <your-fork-url>`
2. Create a new branch for your change.
3. Sign off your commits with `git commit -s`.
4. Submit a pull request using the pull request template.

Translation contributions must follow `docs/TRANSLATION_SPEC.md`, cite the
source text, record model and prompt provenance for AI drafts, and must not
copy copyrighted translation text. All translation pull requests require
human review.
