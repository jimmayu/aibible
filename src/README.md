# Translation pipeline

The pipeline package lives in `mabt/` at the repository root so
`python3 -m mabt` works without extra path setup. This directory remains the
documented home of pipeline work.

Current commands do ingest, segmentation checks, issue dry-run, and token
estimates. They make no model calls and spend nothing.

```bash
python3 -m mabt ingest --book ephesians
python3 -m mabt segment --book ephesians --check
python3 -m mabt issues --book ephesians --dry-run
python3 -m mabt run --book ephesians --stage all --dry-run
```

Normalized tokens are written to `data/source/normalized/`. Segmentation lives
in `data/pericopes/`. Historical scripts remain in git history. New work should
follow `docs/TRANSLATION_SPEC.md`, `PHILOSOPHY.md`, `ROADMAP.md`,
`docs/DATA_SCHEMA.md`, and `docs/PIPELINE_DESIGN.md`. Canonical English output
belongs in `data/bible/`.
