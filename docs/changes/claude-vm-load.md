MINOR
Fewer and shorter runs on the test VM. The figures come from the runs of December 2026.
- `scripts/git-hooks/pre-push`: a push of a branch also runs the text and style checks (code standard, plain text, docs links, instructions). It runs them on the pushed commit. A red one blocks the push. Until now they ran only in CI, after up to 20 minutes on the VM. The checks read the files on disk, so an open change in a tracked file blocks the push too: commit it or undo it first.
- `reusable-ps51.yml`: when only documents changed since a green run of the last 24 hours, the suites do not run again. The green run keeps the list of its files in the GitHub cache, and the next run compares (`scripts/docs_only.sh --since`). A re-run always runs the suites. `reusable-local-checks.yml` still runs in full: the local checks of a project read more files.
- Both workflows: a pull request into a branch other than the default branch always gets the full run.
- `scripts/docs_only.sh`: a document that a PowerShell file names only in a help block no longer starts the full run.
- `reusable-local-checks.yml`: a run after a time-out on the same commit stops at once, until the pull request has a line `Timeout cause <commit>: <text>`.
- `scripts/check.sh` starts the project checks (`scripts/check.local.sh`) before every other step. `CHECK_DEADLINE` counts from the start of the run. Started last, they lost 134 to 187 s of the 1,080 s.
- `scripts/move_kit_pins.py` gives each caller of `reusable-local-checks.yml` its new permission (`actions: read`), and each caller on pull requests the draft lane of the template. The lane comes as a whole or not at all.
A project must run `move_kit_pins.py` in its sync pull request: GitHub starts no job for a caller without this permission.
