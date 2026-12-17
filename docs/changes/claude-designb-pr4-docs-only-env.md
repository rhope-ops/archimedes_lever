MINOR
scripts/check.sh always sets CHECK_DOCS_ONLY for scripts/check.local.sh: 1 on a docs-only full run (only pure docs markdown changed against origin/main, CHECK_ALL not 1), else 0. A value from the environment is ignored. Plan docs/plans/2026-12-17-simple-fleet-checks.md, PR 4.
Apps do nothing now. Do not skip a test on CHECK_DOCS_ONLY=1 yet: the skip waits for plan PR 5, which first makes the check stamp and receipt show a docs-only run. A check.local.sh run alone (no check.sh) treats a missing value as 0.
