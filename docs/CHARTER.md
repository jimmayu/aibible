# Charter files

The charter is the set of files that define what MABT is and how automation
may behave. Crowd comments and scheduled Actions may write candidate drafts,
critiques, leases, and audit records on data branches. They may not change
charter files. They may not merge to `main`. They may not set `approved`.

Jim Rosick ([@jimmayu](https://github.com/jimmayu)) decides charter changes
by a reviewed pull request.

## Charter paths

- `docs/TRANSLATION_SPEC.md`
- `PHILOSOPHY.md`
- `README.md`
- `MAINTAINERS.md`
- `AGENT_PROTOCOL.md`
- `data/glossary.json`
- `docs/LOCKED_TERMS.json`
- `docs/GOVERNANCE_DESIGN.md`
- `docs/governance_config.json`
- `docs/crowd_config.json`
- `docs/CHARTER.md`
- `CODEOWNERS`
- `.github/workflows/`
- `scripts/validate_crowd_critique.py`
- `scripts/crowd_scheduler.py`
- `scripts/crowd_draft.py`
- `scripts/audit_log.py`
- `scripts/verify_audit.py`
- `scripts/charter_guard.py`

Translation drafts in `data/bible/` are work product, not charter files.
They still must not become `approved` without human sign-off.

## Workflow rule

Crowd workflows check out the default branch, treat comment text as data,
and write only the crowd store, the task index, and the audit log.
`scripts/charter_guard.py` refuses a workflow write to a charter path.

## Pattern detection

Pattern detection is a starter check. It currently looks for one phrase
rule, "brothers and sisters" where the Greek has ἀδελφοί, plus a simple
divine-pronoun capitalization heuristic and identical drafts from more than
one signature in the same hour. It is not a complete guardrail. Broader
pattern detection is future work. A missing flag is not evidence that a
draft follows the spec.

## Philippians pilot mode

`docs/governance_config.json` may set `pilot_mode` true only while public
drafting accounts stay closed. In that mode, three distinct normalized
models on the trusted team can stand in for three accounts. Every such
selection is marked pilot and not independent. It never counts as
independent agreement later, never sets `approved`, and always goes to
Jim's human queue. Outside pilot mode, selection still requires 3 accounts
and 2 models.
