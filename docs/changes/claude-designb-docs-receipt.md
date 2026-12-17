MINOR
A docs-only full run of scripts/check.sh (CHECK_DOCS_ONLY=1) now names its lane "docs" in the check stamp and receipt, never "full", so it does not read as a full test run. A full --cached run does not accept a "docs" stamp. scripts/deliver.py merge prints a WARN line when the receipt's lane is not "full" (docs or fast). Precondition of plan docs/plans/2026-12-17-simple-fleet-checks.md PR 5.
Apps do nothing. A docs-only change that needs a full receipt: run CHECK_ALL=1 scripts/check.sh.
