# GitHub settings Jim must apply by hand

This repository does not change GitHub settings. The written charter is a
policy until these protections exist.

1. Protect `main`: require a pull request, require the `housekeeping`,
   `content`, and `site` checks, require CODEOWNERS review, and block force
   pushes.
2. Restrict who can push to `main` to Jim.
3. Add a ruleset so charter paths cannot be merged without Jim's review.
4. Protect `crowd-critiques` and `audit-log` against deletion and force
   push. Allow the Actions workflows to append.
5. Keep fork pull request workflows read-only.
6. Keep Actions from approving pull requests.
7. Leave workflow permissions no wider than issues, labels, and the data
   branches they must write.
8. Require two-factor authentication for anyone later given write access.
9. Turn on secret scanning and push protection if they are not already on.
10. Keep hosted model keys out of Actions unless Jim later approves a paid
    maintainer run.

Until those settings exist, automation is constrained by code and by Jim's
review, not by a repository lock.
