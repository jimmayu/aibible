# GitHub settings Jim must apply by hand

This repository does not change GitHub settings. The written charter is a
policy until these protections exist.

Jim is the sole maintainer. Pull requests in this repository are authored
under his account, and GitHub does not let an author approve his own pull
request. Required approvals and CODEOWNERS review would therefore block
every merge. Keep those approval requirements off until a second maintainer
can review Jim's pull requests. Jim stays in control through required
checks, a pull request requirement, blocked force pushes and deletions, and
by remaining the only account with admin access.

Verified on 2026-12-31 against the live repository. Items marked already in
place were read from the ruleset or the branch list. Items marked unverified
could not be read with the token available to this check.

## Already in place

Ruleset **Protect main**, id `30745347`, is active on the default branch.
Read it at Settings, Rules, Rulesets, Protect main.

- A pull request is required before merge. The ruleset sets required
  approving reviews to 0 and leaves CODEOWNERS review off.
- The `housekeeping` check is required.
- Force pushes are blocked (`non_fast_forward`).
- Branch deletion is blocked.

`main` reports as protected. `jimmayu` is the only collaborator, with the
admin role.

## Settings to add or confirm

1. **Required checks `content` and `site`.** Settings, Rules, Rulesets,
   Protect main, Require status checks to pass. Add `content` and `site`
   beside the existing `housekeeping` check. Not in place yet: the ruleset
   currently requires only `housekeeping`.

2. **Keep required approvals at 0 and CODEOWNERS review off.** Settings,
   Rules, Rulesets, Protect main, Require a pull request before merging.
   Leave "Required approvals" at 0. Leave "Require review from Code Owners"
   unchecked. Already in place. Turn both on only after a second maintainer
   exists who can approve pull requests authored by Jim.

3. **CODEOWNERS for later maintainers.** The file `CODEOWNERS` already names
   Jim. Leave the file in place so a later ruleset can require code-owner
   review without rewriting ownership. Do not enable that ruleset option
   while Jim is the only person who can approve.

4. **Restrict who can push and merge `main` to Jim.** Settings, Collaborators
   and teams: leave Jim as the only admin, and do not grant write access to
   anyone else. Optionally, on ruleset Protect main, enable "Restrict
   updates" and add only Jim as a bypass actor. Do not enable Restrict
   updates with an empty bypass list, or merges can lock. Collaborator list
   already shows only Jim. Restrict updates was not present on the ruleset
   when it was read.

5. **Charter-path protection without a self-approval lock.** Settings, Rules,
   Rulesets, New ruleset. Target `main`. Require a pull request. Do not
   require an approving review that Jim cannot give on his own pull request.
   When a second maintainer exists, require CODEOWNERS review on this
   ruleset so charter paths still need Jim. Not in place: the repository has
   only the Protect main ruleset.

6. **Protect `crowd-critiques` and `audit-log`.** Settings, Rules, Rulesets,
   New ruleset. Target those branch names. Block deletion and block force
   pushes. Add GitHub Actions as a bypass actor so the crowd and audit
   workflows can append. Not in place: `crowd-critiques` is unprotected, and
   `audit-log` does not exist yet.

7. **Fork pull request workflows stay read-only.** Settings, Actions,
   General, Fork pull request workflows from outside collaborators. Choose
   the read-only option, and do not send write tokens or secrets to fork
   workflows. Unverified: the Actions permissions API was not readable.

8. **Actions cannot approve pull requests.** Settings, Actions, General,
   Workflow permissions. Leave "Allow GitHub Actions to create and approve
   pull requests" unchecked. Unverified for the same reason.

9. **Workflow permissions stay narrow.** Settings, Actions, General,
   Workflow permissions. Prefer read repository contents by default. Each
   workflow file should request only the issues, pull requests, and contents
   permissions it needs. The workflow files already declare those
   permissions. The repository default is unverified.

10. **Two-factor authentication.** Account settings, Password and
    authentication, for Jim now, and for anyone later given write access.
    Unverified.

11. **Secret scanning and push protection.** Settings, Code security and
    analysis. Turn on secret scanning and push protection if they are not
    already on. Unverified: the repository security settings were not
    readable.

12. **No hosted model keys in Actions.** Settings, Secrets and variables,
    Actions. Do not add a hosted model key unless Jim later approves a paid
    maintainer run. This is an operational rule, not a ruleset toggle.

Until the missing settings exist, automation is constrained by code and by
Jim's review, not by a complete repository lock.
