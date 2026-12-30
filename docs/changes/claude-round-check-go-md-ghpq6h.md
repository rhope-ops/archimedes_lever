MINOR

- `scripts/check_round.py`: go.md must be the page of the newest round. The check fails when `docs/ROUND-<N>.md`, a file under `rounds/` or a round source has a higher round number, when go.md does not name the build or have the steps of its round, when go.md says that there is no round and the newest round has no "passed", and when a change deletes go.md.
- `scripts/docs_only.sh`: a pull request that changes only go.md is docs only, also when a PowerShell file names go.md. The heavy steps do not run; the required checks report.
- Round skill: go.md is part of the pull request of the round, and the author opens go.md on main before BUILD READY.

A project must do this:

- Sync. No file format changes.
- ion, archon and anax: add `go.md` to the docs-only rule of `scripts/check.local.sh`. Without it, `runner / local-checks` still runs every project test.
