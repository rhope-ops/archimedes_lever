PATCH
Fleet audit items 4 and 8 (docs/plans/2026-12-14-audit-decisions.md).
- Item 4: `POWERSHELL_TELEMETRY_OPTOUT=1` in `scripts/check.sh`, `scripts/code_standard.py` and the reusable workflows `reusable-check.yml`, `reusable-local-checks.yml`, `reusable-ps51.yml`. PowerShell 7 no longer sends usage data to a public host during checks (hard rule 2 tightening).
- Item 8: a failed or soft-failed (WARN) step in `scripts/check.sh` prints every FAIL line above its last 25 lines, then the last 25 lines; a last line with no newline is ended.
A project must do nothing; the next kit sync brings it.
