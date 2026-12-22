MAJOR
Hard checks (kit 3.0.0). What changed:

- `scripts/nipr_guard.py`: rule NIPR-HOST (a request may name only a DoD365 host or 127.0.0.1); the guard also reads .js, .html, .css, .cmd and .bat files.
- `scripts/check_content.py`: one list of provider token rules (`check_content_scan.TOKENS`, from gitleaks 8.30.1) for files, commits and tool calls.
- `scripts/check.sh`: the last line names passed, warned and skipped steps, and a WARNED line names the steps. The steps "code standard" and "kit lock" are hard. New steps: "workflow files" (`scripts/workflow_check.py`) and "shell syntax".
- `scripts/code_standard.py`: fails on findings that the merge base with origin/main does not have, C7 included. Old findings and kit files in a project warn.
- New step "app manifest" (both lanes, an app with an Anax lock): `scripts/anax_stub.py manifest` checks `scripts/paste_bundles.json` against the schema of the locked engine. CI installs `scripts/manifest-requirements.txt` (jsonschema, hash-pinned).
- `scripts/check_blocks.py --settings`: every kit hook must be in `.claude/settings.json` exactly as the kit writes it. Hooks of the project are allowed.
- `scripts/check_round.py`: a change of `go.md` needs the one header line.
- `reusable-local-checks.yml`: one job, `local-checks`, in place of a light and a heavy job. The required check name does not change.
- `scripts/sync_fleet.sh`: uses a release tag only when it equals the tag on origin.
- Kit only: `scripts/guard_exit_test.py`, `tests/check_steps.txt`; self-tests of marks, kit_package, move_kit_pins, social_preview and the eval grader run in the full lane.

- PowerShell tests run once, on Windows PowerShell 5.1, in the job `ps51` (`docs/rules/powershell-tests.md`). New step "ps51 suites" (`scripts/ps51_suites.py`): each test script has such a run. The check runs in both jobs. `local-checks` has no `pwsh`, and the input `ps_by_ps51` has no effect. A `ps51` job that runs no suite fails.
- `scripts/docs_only.sh`: a changed document that a PowerShell file names (for example `go.md`) is not docs-only, so the job `ps51` runs its suites. It reads the PowerShell files of the base. It works in a project after the sync PR is merged.
- New check of PnP calls (`scripts/Find-PnPCallFault.ps1`, `scripts/pnp-1.12.0.json`): commands, parameters and parameter sets of PnP.PowerShell 1.12.0; a delete uses the Recycle Bin or has the comment `# permanent-delete: <reason>`, which each run prints as a WARN line.
- `scripts/check.sh`: a step whose findings only warn does so only with exit code 1 and the result line of its own checker; all else fails. In GitHub Actions a missing ruff, shellcheck, bandit or gitleaks fails, unless a named step of the workflow does that check. A skip inside a passed step is printed and counted. With `CHECK_PLAYWRIGHT_REQUIRED=1` a skipped browser test fails. A shellcheck finding of level error and a fleet reuse finding FR-2 fail. bandit reads every tracked Python file outside `tests/`.
- CI downloads the pinned actionlint (Linux jobs: also gitleaks) once for each runner (github.com and release-assets.githubusercontent.com; SHA-256 in `toolchain.json`). With no actionlint, the step "workflow files" fails in GitHub Actions.
- `scripts/check.sh` runs the content check in GitHub Actions too. A job with no name list runs every check but the names and says so; the job `ps51` checks the names and the commits, as before. A project with PowerShell files and no `ps51` caller fails.
- Kit only: `scripts/release_smoke.py` installs from its own full copy of the kit commit. Each command it starts ends with its whole process group. Not covered: on Windows, a script that is killed (the time limit works there; a CI job ends its own processes).
- `reusable-ps51.yml`: one job, `ps51`, in place of `ps51-light` and `ps51`. The required check `runner / ps51` keeps its name. No required check and no workflow of the 8 projects names `ps51-light` (read on 2026-12-22).
- `reusable-ps51.yml`: the time limit of the job is 30 minutes. The longest measured run took 11 minutes, and the job now has more suites.
- `reusable-ps51.yml`: a folder of `ps_paths` with a `+` at its end holds the parts of one script. They are joined in name order and linted as one.
- `scripts/git-hooks/pre-push`: a guard self-test starts without the Git variables of the push, so in a linked worktree it cannot write to the repo that is pushed. The scans still read that repo. Each self-test that makes a repo clears these variables itself; `guard_exit_test.py` looks for one that does not.
- `scripts/check.sh`, steps "usaf palette", "teams card" and "app tiles": on Windows they read the path of the locked file without its line-end characters. A path that is no file fails the step, because then the check did not start. Findings can appear that a Windows run did not show before; fix them in the sync PR.
- Kit only: the workflow `kit-ps51` runs the kit's PowerShell tests and lint on Windows PowerShell 5.1.

What a project must do:

- The first sync PR is red on the step "ps51 suites" until the project has its own commit: tests moved to the `ps51` job, `tests/ps51_suites.txt`, and `ps_paths` with the test folders.
- In `scripts/check.local.sh`: start no PowerShell suite when `CHECK_PS_BY_PS51` is 1. In Python tests: `powershell.exe` on Windows. Add `tests/ps51_suites.txt` for suites that the `ps51` job does not find by itself.
- The kit scripts read the output of Python with Windows line ends. The self-test runs one lane with them and compares the results.
- In `.github/workflows/ps51.yml`: `ps_paths` names each folder with PowerShell files, tests included.
- Fix each finding of the PnP check. A command that has no such parameter always stops on the work computer.
- A repo with browser tests has `tests/playwright.lock`.

- Run `scripts/check.sh` after the sync and fix each finding it names. A request to a host outside the list is removed; there is no setting that allows a host.
- A test sample that names a public host belongs in a file under `tests/`.
- Each round id in `scripts/paste_bundles.json` has the form that the schema of the locked engine wants (`R` and 2 or more digits).
- When `go.md` changes, write its header line in the form that the check prints.

Order of the project syncs for this release:

1. Merge the open round pull requests of a project first.
2. Pilot: sync Nomos. Wait until its `local-checks` and `ps51` jobs are green on the local runner.
3. Sync the other 7 projects the same day.
