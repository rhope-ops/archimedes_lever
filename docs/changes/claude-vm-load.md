MINOR
Fewer and shorter runs on the test VM. The figures come from the runs of December 2026.
- `scripts/git-hooks/pre-push`: a push of a branch also runs the text and style checks (code standard, plain text, docs links, instructions). It runs them on the pushed commit. A red one blocks the push. Until now they ran only in CI, after up to 20 minutes on the VM.
- `reusable-ps51.yml`: when only documents changed since a commit where this check passed, the suites do not run again (`scripts/docs_only.sh --since-pass`). The log names that commit. `reusable-local-checks.yml` still runs in full: the local checks of a project read more files.
- Both workflows: a pull request into a branch other than the default branch always gets the full run.
- `scripts/docs_only.sh`: a document that a PowerShell file names only in a help block no longer starts the full run.
- `reusable-local-checks.yml`: a run after a time-out on the same commit stops at once, until the pull request has a line `Timeout cause <commit>: <text>`.
- `scripts/check.sh` starts the project checks (`scripts/check.local.sh`) before every other step. `CHECK_DEADLINE` counts from the start of the run. Started last, they lost 134 to 187 s of the 1,080 s.
- `scripts/move_kit_pins.py` gives each caller of the two workflows its new permission (`checks: read` or `actions: read`), and the draft lane of the template.
A project must run `move_kit_pins.py` in its sync pull request: GitHub starts no job for a caller without these permissions.
