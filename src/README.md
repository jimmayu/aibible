# Translation pipeline

The pipeline package lives in `mabt/` at the repository root so
`python3 -m mabt` works without extra path setup. This directory remains the
documented home of pipeline work.

Current commands do ingest, segmentation checks, issue dry-run, and the
Ephesians M4 runner. Dry-run is the default and spends nothing. A live run
needs `--allow-paid` and `PPQ_API_KEY` on the operator machine. See
[docs/OPERATOR_M4.md](../docs/OPERATOR_M4.md).

```bash
python3 -m mabt ingest --book ephesians
python3 -m mabt segment --book ephesians --check
python3 -m mabt issues --book ephesians --dry-run
python3 -m mabt run --book ephesians --pericope ephesians.p01
```

Normalized tokens are written to `data/source/normalized/`. Segmentation lives
in `data/pericopes/`. Historical scripts remain in git history. New work should
follow `docs/TRANSLATION_SPEC.md`, `PHILOSOPHY.md`, `ROADMAP.md`,
`docs/DATA_SCHEMA.md`, and `docs/PIPELINE_DESIGN.md`. Canonical English output
belongs in `data/bible/`.
