PATCH
- Private repos: the GitHub-hosted jobs (repo-checks, content-check, bandit, gitleaks, pr-guard, branch-cleanup, audit-due, codeql) are skipped (the job `if:` needs a non-schedule event from a public repo, or the kit itself: a schedule payload has no repository field), because they do not start (billing) and only make red checks and failure mail. The ps51 runner runs the same checks in reusable-local-checks.yml. The Administrator, 2026-12-09: "I will not make these public again, so tune the guards accordingly. lever can remain public".
- Files: the reusable workflows (job `if:`) and docs/templates/workflows/ (caller `if:`). The public kit repo keeps all hosted jobs.
- Not covered: branch-cleanup and audit-due have no runner on a private repo; delete merged branches by hand until they move to the ps51 runner.
- reusable-codeql.yml: its old gate (private == false) let a schedule run on a private repo, because a missing field equals false; it now uses the same gate.
- The kit's own check.yml and security.yml (copied to apps by sync_baseline.py) get the same gate; the kit keeps all its jobs.
