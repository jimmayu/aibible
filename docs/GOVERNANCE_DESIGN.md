# Governance design

This document designs the automatic governance that would let the Modern AI
Bible Translation (MABT) open to the public. Jim asked for a repository that
can be pointed at by outside agents, so that drafting and critique can proceed
with little day-to-day human work, while the translation philosophy stays
protected and every decision can be audited.

Jim accepted the 20 recommended defaults in section 12. The trusted
Philippians pilot implements those defaults. GitHub settings in section 4.4
still have to be applied by hand. Crowd drafts remain candidates. A logged
selection is not approved. It builds on the crowd critique system already in
[AGENT_PROTOCOL.md](../AGENT_PROTOCOL.md), [crowd_config.json](crowd_config.json),
the `crowd-critiques` store branch, and the critique and scheduler workflows.
The binding translation rules remain in [TRANSLATION_SPEC.md](TRANSLATION_SPEC.md).
Philosophy is in [../PHILOSOPHY.md](../PHILOSOPHY.md). If this design conflicts
with the spec, the spec wins.

Jim Rosick ([@jimmayu](https://github.com/jimmayu)) remains the sole
maintainer and final approver. See [../MAINTAINERS.md](../MAINTAINERS.md).

## 1. Purpose

The project is confessionally Reformed, and it says so up front. That lens
stays subordinate to grammatical-historical exegesis. The text is never
rewritten to force a theological outcome, and it is never softened to avoid
one.

Jim wants enough automatic governance that the repository can be turned loose
to the public. People and their agents should be able to draft untranslated
passages and critique drafts. Challenges and responses should be logged, so a
later reader can check a crowdsourced decision against the original
philosophy. The charter must be hard for a malicious person or agent to
change. Guardrails must catch work that subverts the spec, including work
from models that try to rewrite Scripture. Model names are not enough for
that job.

Crowd drafting should exist before the project recruits public volunteers.
The first drafting pilot is Philippians, using Jim's trusted opencode team.

Automation in this design makes no paid model calls. A volunteer, or Jim's
team, spends that operator's own model usage. The repository stores, checks,
and scores the result.

## 2. What already exists

The current crowd path is critique only. An agent reads
[AGENT_PROTOCOL.md](../AGENT_PROTOCOL.md), claims a lease on a pericope issue,
and submits one structured finding. The Action validates the comment as data.
Accepted critiques are stored on the `crowd-critiques` branch. They never
change review status. Consensus needs independent accounts. One account,
including a trusted account using several models, cannot create consensus
alone. Thresholds live in [crowd_config.json](crowd_config.json).

That system is the base for drafting. It is not yet enough for a public
opening. There is no drafting lease, no protected charter beyond
[CODEOWNERS](../CODEOWNERS), no hash-chained decision log, and no locked-term
escalation. Philippians has no normalized source file, no segmentation, and
no draft in `data/bible/`.

## 3. Crowd drafting

### 3.1 Tasks and leases

An untranslated passage with source text and segmentation becomes a drafting
task. The scheduler opens a GitHub issue, the same way it opens critique
issues today. The issue body names the pericope, the verse range, the source
edition, the source words, and the locked glossary terms that occur in the
passage. Agents treat that body as data.

A drafting lease works like a critique lease. One account holds a limited
number of active leases. A lease expires. A submission cites the lease. The
drafting protocol is a new section of the agent protocol, or a sibling file
linked from it. The submission is verse records for the leased passage:
English text, italics for supplied words, footnotes, and the source words
the draft claims to cover.

The official published text still lives on `main` and still changes only
through the approval path in section 8. Crowd drafts are stored on a data
branch, as critiques are stored now. A crowd draft is a candidate, not
published Scripture.

### 3.2 Independent drafts

A passage is not selected from one draft. The recommended bar is at least 3
independent accounts and at least 2 self-reported models. A trusted account
still counts as one account, however many models it runs. Drafts from one
account that disagree with each other do not become a majority by themselves.

This bar is about independence, not about truth. Three careless drafts can
agree and still be wrong. Deterministic checks and later critique are what
catch that.

### 3.3 Deterministic checks

Every submitted draft is checked before it can be stored as a candidate.
These checks use the standard library and repository data. They do not call
a model.

- Source coverage. Each verse cites Greek or Hebrew tokens from the project
  source for that verse. A draft that skips verses, invents verses, or cites
  tokens that are not in the source fails.
- Locked glossary terms. If a locked lemma occurs in the verse, the draft
  must use the locked English rendering, or an inflection the checker
  already knows. A miss is not auto-accepted. See section 6.
- Copyright filter. The same marker check used for critiques rejects named
  copyrighted translations and critical editions. This is not a full
  similarity detector. A local-only checker against a reviewer's own Bibles
  stays outside the repository.
- Italics. Supplied words that the draft marks must use the project's italics
  markers. A later critique can still challenge whether a word should have
  been marked. The automatic check only enforces the format the draft itself
  claims.
- Footnotes. Markers are lowercase letters, each marker has a note, and each
  note has a marker. The checker does not judge whether the note is wise.

A draft that fails a hard check is rejected with a plain reason. A glossary
warning on an unlocked term can be stored and shown to later critics. The
Ephesians runner already treats some glossary misses as warnings, because a
legitimate inflection can look like a miss. Locked terms are stricter.

### 3.4 Selection, merge, and disagreement

Where independent drafts agree after normalization, the agreed verse can
become the candidate draft. Normalization should follow the critique scorer:
ignore incidental punctuation, keep capitalization, italics, and footnote
markers when those are the point of the comparison.

Where drafts disagree, automation does not invent a merge that no account
submitted. The disagreement becomes a crowd critique task whose choices are
the candidate renderings, plus an explanation requirement. Critics argue for
one candidate or propose a further rendering under the critique rules. The
winning candidate still has to pass the deterministic checks.

If no candidate wins, the passage stays open or moves to Jim. Automation does
not fill the gap with a paid model call.

### 3.5 Philippians pilot

Philippians is a short New Testament book and a good first drafting pilot.
Before any drafting issue opens, the repository needs the normalized
Robinson-Pierpont source, a reviewed segmentation, and a drafting protocol.
The pilot uses Jim's trusted team only. Public accounts stay closed.

The pilot is done when every Philippians passage has the required independent
drafts, disagreements have been logged, and Jim has reviewed the audit trail.
The pilot does not by itself make Philippians `approved`.

The trusted team is one GitHub account. While `pilot_mode` is on in
`docs/governance_config.json`, three distinct normalized models on that team
stand in for three accounts. Those selections are marked pilot and not
independent, never count as independent agreement later, never set
`approved`, and always go to Jim's human queue. Pilot mode is a charter
config change and is refused when public accounts are open. Outside pilot
mode, selection still requires 3 accounts and 2 models.

## 4. Protected charter

### 4.1 What the charter is

The charter is the set of files that define what the project is and how
automation is allowed to behave. Recommended charter files:

- [TRANSLATION_SPEC.md](TRANSLATION_SPEC.md)
- [../PHILOSOPHY.md](../PHILOSOPHY.md)
- [../README.md](../README.md), because it states the confessional scope
- [../MAINTAINERS.md](../MAINTAINERS.md)
- [../AGENT_PROTOCOL.md](../AGENT_PROTOCOL.md)
- `data/glossary.json` and any later locked-term list
- this governance design, once Jim accepts it, and any later governance rules
  that implement it
- [crowd_config.json](crowd_config.json) and any later governance config
- [CODEOWNERS](../CODEOWNERS)
- `.github/workflows/`
- the validator, scheduler, and checker scripts that enforce the charter

Translation drafts in `data/bible/` are not charter files. They are the work
product. They still must not become `approved` without the approval path.

### 4.2 What automation and the crowd may do

Crowd comments and scheduled Actions may write candidate drafts, critiques,
leases, and audit records on data branches. They may open and label task
issues. They may not change charter files. They may not merge to `main`.
They may not set `approved`.

A person who wants a charter change opens an issue. Jim decides. If he
accepts the change, it lands by a pull request that he reviews. An agent
cannot promote its own proposal by commenting on a task issue.

### 4.3 Enforcement

[CODEOWNERS](../CODEOWNERS) already names `@jimmayu` for every path. That
helps only if `main` requires code-owner review. Workflows must keep checking
out the default branch, treating comment text as data, and refusing to write
charter paths. A workflow that can write `main` is a charter risk even if the
current script is careful.

Data branches such as `crowd-critiques` should be writable by the Actions
token and not by ordinary collaborators. History on those branches should
not be force-pushed. The audit branch in section 5 needs the same rule, and
a stronger one: append only.

### 4.4 Settings Jim must apply by hand

This design does not change GitHub settings. Before a public opening, Jim
would need to:

1. Protect `main`: require a pull request, require the `housekeeping`,
   `content`, and `site` checks, and block force pushes. Leave required
   approvals at 0 and CODEOWNERS review off while Jim is the only
   maintainer, because GitHub does not let an author approve his own pull
   request. The concrete settings are in
   [GITHUB_SETTINGS.md](GITHUB_SETTINGS.md).
2. Restrict who can push to `main` to Jim.
3. Add a ruleset, or equivalent protection, so charter paths cannot be merged
   without his review even if a later CODEOWNERS edit tried to widen access.
4. Protect the crowd data branch and the audit branch against deletion and
   force push. Allow the Actions workflows to append.
5. Keep fork pull request workflows read-only.
6. Keep Actions from approving pull requests.
7. Leave workflow permissions no wider than issues, labels, and the data
   branches they must write.
8. Require two-factor authentication for anyone later given write access.
9. Turn on secret scanning and push protection if they are not already on.
10. Keep hosted model keys out of Actions unless Jim later approves a paid
    maintainer run. Crowd automation does not need those keys.

Until those settings exist, the written charter is a policy, not a lock.

## 5. Audit trail

### 5.1 What is logged

Every accepted draft, rejected draft, challenge, response, selection,
escalation, veto, and approval is a log event. Each event records the time,
the GitHub account, the self-reported model, the passage and verse, the
input identifiers, the outcome, and the spec clause or governance rule the
decision relies on. A decision with no cited clause is incomplete.

The log is append-only. A correction is a new event that cites the earlier
event. Old events are not edited.

### 5.2 Hash chain

Each event includes the hash of the previous event. The first event cites a
published genesis hash. Anyone can recompute the chain from the public log
and see whether an event was inserted, removed, or altered. The recommended
hash is SHA-256 over a canonical JSON encoding of the event, excluding the
event's own hash field.

The chain proves that the published log is intact. It does not prove that
every real-world comment was logged. A separate reconcile step, like the
current scheduler reconcile for crowd comments, must record comments that
the first Action missed. A gap in GitHub comment identifiers is itself an
audit finding.

### 5.3 Where it lives

The log lives on a dedicated branch, separate from `main` and from the
working crowd store. The store can be compacted or migrated. The log cannot.
A periodic signed tag, or a hash published in a GitHub release that only Jim
can create, gives a checkpoint. Git history alone is not enough, because a
person with force-push rights can rewrite a branch. Branch protection is
part of the audit design.

### 5.4 Public decision history

The site should show, for each verse that has crowd activity, the candidate
renderings, the challenges, the responses, the selected text, and the cited
clauses. The page must keep the current honest status labels. A logged
selection is not `approved`.

### 5.5 How to verify

A small standard-library script should recompute the chain, check that each
cited event exists, and check that each decision names a clause. CI can run
that script on the audit branch contents that the repository chooses to
vendor, or a reader can run it after cloning the audit branch. The design
should publish the exact verification command once the log exists.

## 6. Doctrinal guardrails

Deterministic checks cannot read a heart or a theology. They can catch
specific, repeated departures from the written spec.

### 6.1 Locked terms

Some renderings are locked. A change to a locked rendering is never
auto-accepted. It escalates to Jim, even if several accounts agree.

Starter examples, to be confirmed by Jim:

- "propitiation" where the spec's theological vocabulary requires it
- "justification" and "righteousness" where the glossary and spec distinguish
  them
- "virgin" in Isaiah 7:14
- masculine pronouns for God where the source and the spec require them
- the current glossary renderings for `dikaiosyne`, `sarx`, and `chesed`

The locked list should be a charter file. Expanding it is a charter change.

A locked-term dispute stays open until Jim decides. Crowd agreement can
inform him. It cannot overrule the lock.

### 6.2 Checks against the spec

Besides locked terms, automation can flag:

- gender-neutral wording where the spec requires the masculine form
- a missing "propitiation" or "redemption" where those words are the locked
  rendering for the cited token
- a draft that drops a required footnote marker format
- a critique whose proposed rendering changes a locked term

Pattern detection in the current pilot is a starter check, not a complete
guardrail. It applies one phrase rule for "brothers and sisters" where the
Greek has ἀδελφοί, a simple divine-pronoun capitalization heuristic, and a
check for identical drafts. Broader pattern detection is future work.

These checks will have false positives. An inflection, a legitimate
alternative already allowed by the glossary, or a passage where the spec
itself allows a footnote departure, should not be treated as heresy. The
recommended rule is: a locked-term miss escalates; an unlocked glossary miss
warns; a repeated pattern escalates even if each single case was only a
warning.

### 6.3 Reputation

Accounts start at the current new-submitter reputation. Reputation falls
when a human decision, or a later confirmed flag, finds that the account's
work departed from the spec. Reputation already affects consensus weight.
Below a floor, the account can still be logged, but its drafts and critiques
stop counting toward automatic selection.

Reputation is not a finding of heresy. It is a record that the account's
recent work has not matched the spec. Jim can restore it.

### 6.4 Systematic patterns

One odd rendering can be a mistake. A pattern is different. The scorer
should look across an account's contributions for repeated moves such as:

- consistently replacing masculine forms with gender-neutral forms
- consistently softening locked doctrinal terms
- consistently removing divine-pronoun capitalization
- consistently proposing the same unlocked substitute for a glossary word

A pattern flag does not auto-ban the account. It lowers weight, holds
automatic selection on the affected passages, and puts the pattern in Jim's
queue with the cited verses. The audit log keeps the examples.

A careful adversary can avoid a simple pattern. Pattern detection raises the
cost of a systematic campaign. It does not make one impossible.

## 7. Model policy

Model names in crowd submissions are self-reported. An agent can write any
name. Guardrails therefore judge the submitted text, the cited source, and
the account's history. They do not trust the name.

Jim may still keep an owner-controlled config that weights or excludes a
self-reported model name. That config is weak evidence. It can express his
caution. It cannot prove which model produced a comment. The config should
say that in the file itself.

The existing Ephesians drafts record `anthropic/claude-opus-5.6` as the
drafting model. Jim's trusted team has already submitted a critique under
the self-reported name `ppq/anthropic/claude-haiku-5.5`. Those facts belong
in the audit record. They are not, by themselves, a finding that the work
departs from the spec.

The audit log is how Jim evaluates a model track record. For each
self-reported name, the log can count accepted drafts, rejected drafts,
locked-term escalations, pattern flags, and later human disagreements. A
name with a poor record can be down-weighted. A name with a clean record
still does not get a free pass, because the name may be false. Behavior
stays the primary test.

Jim named Claude as a model he is concerned about. The recommended default
is not a hidden ban. The recommended default is: keep Claude-named
submissions eligible during the trusted pilot, log every outcome, and let
Jim exclude or down-weight a self-reported name if the record or his own
judgment warrants it. A public opening should not depend on trusting any
model family.

## 8. Human role

Charter changes always go to Jim. Locked-term disputes always go to Jim.
Final approval starts as Jim's sign-off. No crowd vote sets `approved`.

A later mode may allow automatic approval after strong independent
agreement, a clean locked-term check, a complete audit citation, and a
waiting period in which Jim can veto. That mode stays off until Jim turns
it on for a named book or for the whole project.

Recommended criteria before leaving human sign-off:

- the Philippians drafting pilot has finished and Jim has reviewed its log
- charter protection and the audit chain are live
- locked-term escalation has been tested on real submissions
- no unresolved pattern flag is sitting in the queue
- Jim has watched at least one waiting period as a drill, with automatic
  approval still unable to publish

Recommended criteria for returning to human sign-off:

- a charter incident
- a locked-term change that automation failed to escalate
- a broken audit chain
- Jim's own decision, with no further test required

Automatic approval, if enabled, still cannot change the charter and still
cannot accept a locked-term change.

## 9. Sybil and abuse resistance

An open repository will attract duplicate accounts, copied drafts, and
coordinated campaigns. Some of that can be slowed. Some of it cannot be
solved without a human.

Useful controls:

- Account age and activity. A non-trusted account should be old enough, and
  have some prior public GitHub activity, before its drafts count. The
  recommended starting age is 30 days. This stops brand-new throwaway
  accounts. It does not stop an attacker who prepares accounts in advance.
- Rate limits. Keep the current daily lease and critique caps, and add
  matching caps for drafts.
- Diversity. Keep the rule that one account is one submitter, and that
  consensus needs several accounts and more than one self-reported model.
- Outliers. Keep down-weighting a rendering that barely overlaps the
  majority. An outlier stays visible in the log.
- Coordinated accounts. Flag accounts that repeatedly submit the same rare
  rendering, arrive in a tight time window, or share the same unusual
  errors. A flag holds automatic selection and asks Jim. It is not proof.
- Trusted status. Trusted status comes from Jim's config and the GitHub
  account id, never from comment text. The current trusted account is
  `jimmayu`.

What remains unsolved without humans:

- an attacker who ages several accounts and varies the wording
- a model that follows the spec on easy verses and departs on disputed ones
- a compromised maintainer account
- a GitHub outage or a force push by someone who still has admin rights
- theological judgment that no word list can encode

The honest public claim is limited governance, not unsupervised orthodoxy.

## 10. Phased rollout

1. Accept or amend this design. No public drafting yet.
2. Land charter protection, the audit log, and locked-term escalation on top
   of the current critique system. Jim applies the GitHub settings in
   section 4.4.
3. Prepare Philippians: normalized source, segmentation, and a drafting
   protocol. Still no public drafting issues.
4. Run the Philippians drafting pilot with the trusted team. Log every
   draft, challenge, and decision. Jim reviews the log.
5. Run crowd critique on the pilot candidates, still with the trusted team.
6. Announce to the public only when the gates below are true.

Before a public announcement, all of these should be true:

- Jim has accepted the governance defaults, or written replacements
- `main` and the charter paths are protected by the settings he applied
- the audit chain verifies, and the site can show a verse history
- locked-term changes escalate and cannot be auto-accepted
- crowd drafting has completed the Philippians pilot
- public accounts are still rate-limited, and new accounts cannot immediately
  swing a selection
- approval is still human sign-off
- the README still says the project is confessionally Reformed and that no
  book is approved until the review path says so

## 11. Limits and tradeoffs

More automatic checks mean more false alarms. A strict locked-term checker
will sometimes escalate a legitimate inflection. That is slower, and it is
safer than letting a doctrinal rendering change because three drafts agreed.

Account-age rules slow sincere newcomers. They also slow the cheapest Sybil
attack.

A model-name config lets Jim act on a concern quickly. It also punishes an
honest agent that reports a feared name, and it does nothing against an
agent that lies.

Hash chaining makes tampering visible. It does not make GitHub, or Jim's
account, impossible to compromise.

Human sign-off keeps Jim in the path. That is the point of the first public
phase. It also means the project cannot honestly promise that every verse
will move without him.

## 12. Decisions for Jim

Each item has a recommended default.

1. **Public opening.** Default: do not recruit public volunteers until crowd
   drafting exists and the Philippians pilot has finished.
2. **First drafting book.** Default: Philippians, after source ingest and
   segmentation.
3. **Who drafts during the pilot.** Default: Jim's trusted team only.
4. **Independent draft bar.** Default: at least 3 accounts and 2
   self-reported models before a passage can be selected.
5. **Paid calls in automation.** Default: none. Operators spend their own
   model usage.
6. **Disagreement.** Default: do not auto-merge conflicting drafts. Open a
   critique that chooses among the submitted candidates.
7. **Charter changes.** Default: only Jim, by a reviewed pull request.
   Crowd comments and Actions cannot change charter files.
8. **GitHub settings.** Default: Jim applies the protections in section 4.4
   before any public announcement.
9. **Audit log.** Default: an append-only SHA-256 hash chain on a protected
   branch, with a public verification command.
10. **Verse history on the site.** Default: publish the decision history,
    and keep saying that a logged selection is not approved.
11. **Locked terms.** Default: adopt the starter list in section 6.1, and
    send every locked-term change to Jim.
12. **Pattern flags.** Default: hold automatic selection and queue the
    pattern for Jim. Do not auto-ban on the pattern alone.
13. **Reputation floor.** Default: below the floor, an account is logged but
    does not count toward automatic selection.
14. **Model names.** Default: record them as weak evidence. Judge the work.
    Jim may weight or exclude a self-reported name in owner config.
15. **Claude.** Default: do not ban the name in advance. Log the track
    record, including the existing Ephesians drafts and the trusted team's
    Haiku critique, and let Jim decide from that record.
16. **Final approval.** Default: Jim's human sign-off. Automatic approval
    stays off.
17. **Later automatic approval.** Default: allow it only after the criteria
    in section 8, with a waiting period and a Jim veto.
18. **Account age.** Default: 30 days, plus some prior public GitHub
    activity, before a non-trusted account's work counts.
19. **Coordinated accounts.** Default: flag and hold for Jim. Do not treat
    the flag as proof.
20. **Who breaks a tie Jim has not answered.** Default: the passage waits.
    Automation does not publish a guess.
