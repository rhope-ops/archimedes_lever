MINOR
scripts/check.sh always sets CHECK_DOCS_ONLY for scripts/check.local.sh: 1 on a docs-only full run (only pure docs markdown changed against origin/main, CHECK_ALL not 1), else 0. A value from the environment is ignored. Plan docs/plans/2026-12-17-simple-fleet-checks.md, PR 4.
Apps may do nothing. An app may read CHECK_DOCS_ONLY in its scripts/check.local.sh: with 1 it may skip its tests that read no docs; it must still run its guards and its tests that read docs. Run alone (no check.sh), treat a missing value as 0.
