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
