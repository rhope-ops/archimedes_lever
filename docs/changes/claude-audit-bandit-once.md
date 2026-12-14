PATCH
Fleet audit item 3 (docs/plans/2026-12-14-audit-decisions.md, option A; Lane B: a new skip). `scripts/check.sh` skips its own bandit run, as a SKIP line, when `CHECK_BANDIT_BY_WORKFLOW=1` inside GitHub Actions (`GITHUB_ACTIONS=true`). `reusable-local-checks.yml` sets it on the "Repo checks" step, because its "Bandit" step runs bandit hash-pinned in its own venv (also when "Repo checks" fails). Local and hook runs are unchanged. One bandit run per local-checks job (about 5,200 runner-seconds per week of CPU, audit row 2).
A project must do nothing; the next kit sync brings it.
