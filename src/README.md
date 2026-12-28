# Translation pipeline

The translation pipeline is being rebuilt. The previous Python scripts in this
directory depended on a `tools/` package that is no longer in the tree, so they
were removed rather than left in a broken state.

Historical code remains available in git history. New pipeline work should
follow `docs/TRANSLATION_SPEC.md`, `PHILOSOPHY.md`, `ROADMAP.md`, and
`docs/DATA_SCHEMA.md`. Canonical output belongs in `data/bible/`.
