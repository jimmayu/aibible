# Translation philosophy

This document states how the Modern AI Bible Translation (MABT) is made, what
it will publish, and what it will refuse. The binding technical rules remain
in [docs/TRANSLATION_SPEC.md](docs/TRANSLATION_SPEC.md). Lessons from earlier
book work are in [docs/METHODOLOGY.md](docs/METHODOLOGY.md). If a later note
conflicts with the spec, the spec wins.

## Essentially literal

MABT aims at formal equivalence. The English should follow the Hebrew or Greek
wording and structure wherever educated adult readers can understand it.
A more dynamic rendering is allowed only when a strictly literal line would be
unintelligible or misleading.

Idioms and culturally specific imagery stay in the main text when they still
convey meaning. A modern explanation belongs in a footnote. Example from the
spec: keep a literal rendering of "gird up the loins of your mind" and explain
it in a note.

The audience is educated adult readers. The English is formal and dignified.
The translation keeps established theological vocabulary such as
"propitiation" and "redemption," and it keeps long sentences where the
original argument or hymn requires them.

Gender language stays accurate to the original. Masculine forms are rendered
as masculine unless the context clearly includes both men and women.

## Italics, footnotes, and glossary

Words supplied for English clarity that are not in the original are italicized.
That includes implied subjects, objects, and other words added for grammatical
flow.

Footnotes are required for alternative renderings, transliterations, idiom
explanations, supplied-word notes, textual variants, and useful
cross-references. Inline markers use lowercase letters.

Key terms follow the mandatory glossary in the spec. Examples: Greek
*dikaiosyne* is "righteousness"; Greek *sarx* is "flesh"; Hebrew *chesed* is
"steadfast love." A departure needs a footnote grounded in context.

YHWH is rendered "LORD" in small caps. Divine names, the Granville Sharp rule,
and pronoun antecedents follow the spec.

## Textual basis

**Old Testament.** MABT translates the Masoretic Text as given in the
Unicode/XML Leningrad Codex (UXLC) from tanach.us. That file is the Hebrew
text with traditional vocalization, cantillation, and verse divisions. It is
not the Westminster Leningrad Codex, and it is not BHS. Septuagint, Dead Sea
Scrolls, or other readings enter a translation decision only when they are
attested in public-domain historical commentaries and they directly affect
the rendering.

**New Testament.** MABT translates the Robinson-Pierpont Byzantine Majority
Text (2018 edition preferred). The project vendors that text as a public
submodule. Morphological tags and Strong's numbers may be used as aids.

These bases were chosen because they are the historic Hebrew and the majority
Greek forms, they can be published without a critical-edition license, and
they match the spec. Copyrighted critical texts such as NA28, UBS, BHS, and
BHQ are out of bounds.

For Majority Text passages that remain under textual debate, including the
Pericope Adulterae (John 7:53-8:11) and the Longer Ending of Mark (16:9-20),
the spec requires brackets in the main text and a footnote on the manuscript
evidence, citing public-domain sources.

## Reformed confession, bounded by exegesis

MABT is confessionally Reformed. That stance is stated up front so readers and
contributors know the project's convictions.

The Reformed lens is subordinate to grammatical-historical exegesis. The
translator first reads immediate context, syntax, morphology, and the author's
usage elsewhere in Scripture. Reformed systematic categories may help only
when ambiguity remains after that work. The faith is to emerge from the text.

The text is never altered to fit theology. In a passage such as Romans 9, the
spec prefers a literal rendering that does not soften either divine election
or human responsibility.

Public-domain historical commentaries (for example Calvin, Henry, Gill, and
other pre-1928 works) may be consulted. Copyrighted modern commentaries may
not.

## AI assistance

AI may draft. Humans decide.

A model can propose English, footnotes, and a short rationale. A second model
may critique that draft against the source text, the spec, and copyright
similarity. Neither model publishes a verse.

Every published verse needs a human review record that includes:

- Source edition (UXLC and/or Robinson-Pierpont, with book, chapter, and verse)
- Model used for the draft
- Prompt version
- Reviewer
- Date

The reviewer checks the draft against the source and the spec, then accepts,
revises, or rejects it. Approval happens through a GitHub pull request.
Jim Rosick ([@jimmayu](https://github.com/jimmayu)) is the final approver.

Existing files in this repository do not yet carry complete review records.
New published work must include them. See [CONTRIBUTING.md](CONTRIBUTING.md).

Drafting should stay at pericope scale. [docs/METHODOLOGY.md](docs/METHODOLOGY.md)
records that focused, glossary-bound, pericope-level work produced the stronger
Ephesians and Daniel drafts, while bulk Matthew drafting lost detail.

## Copyright hygiene

MABT uses only public-domain or openly licensed sources for the biblical text
and for commentary that informs a rendering.

Do not copy wording from copyrighted modern English translations, including
ESV, NIV, NASB, CSB, NLT, NET, NRSV, and similar versions. Do not paste those
texts into drafts, footnotes, issues, or pull requests.

Do not add NA28, UBS, BHS, BHQ, or other copyrighted critical editions.

The spec describes the English style as essentially literal, in the same
family as translations that follow formal equivalence. That is a method
statement. It is not permission to reuse another translation's wording.

Tanach.us site chrome, fonts, and look-and-feel files are not part of this
repository. UXLC attribution belongs in [LICENSE-DATA.md](LICENSE-DATA.md).

## What will not be merged

The maintainer will not merge:

- Translation text that lacks a human review record
- Drafts that copy copyrighted translations or critical texts
- Changes that alter a rendering to force a theological outcome
- Work that ignores the spec's source texts, italics, glossary, or footnote rules
- Placeholder Greek presented as English translation
- Secrets, credentials, or private data
- Contributions that reject the project's confessional Reformed scope

Incomplete books may stay in the tree while they are being repaired. They
should be labeled as drafts or placeholders, not as finished translations.
