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

What a project must do:

- Run `scripts/check.sh` after the sync and fix each finding it names. A request to a host outside the list is removed; there is no setting that allows a host.
- A test sample that names a public host belongs in a file under `tests/`.
- Each round id in `scripts/paste_bundles.json` has the form that the schema of the locked engine wants (`R` and 2 or more digits).
- When `go.md` changes, write its header line in the form that the check prints.
