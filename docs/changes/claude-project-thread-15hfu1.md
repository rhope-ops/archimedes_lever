PATCH
Fixes from the Neon review of the v1.4.0 stack (2026-12-07):
- pr_guard PR-SIZE: a binary image, PDF, ZIP or font counts 0 lines; any other file that git calls binary (a NUL byte in a text file) counts every line of both sides.
- reusable-ps51 clm_tests: the child sets ErrorActionPreference Stop, so a non-terminating error in a CLM test fails the run.
- fleet_guard --staged: FG-PARSE parses the staged copy of each file, not the work tree.
- workflow_pins: "with:" and "secrets:" must be block mappings (one key per line), else PIN-INPUT fails; "secrets: inherit" is allowed. The branch-cleanup caller template now uses a block mapping.
- fleet_guard --add-headers: the header lines go under a ".NOTES" line inside the "<#" block, and a v1.4.1 file gets the ".NOTES" line added. Text before the first help keyword made Get-Help drop .SYNOPSIS (Neon review of archon #43, checked with Get-Help).
- ui_shots: safe extract uses is_relative_to; PNG names hold the whole page path; a new page shows "n/a (new page)".
Projects: sync to the next kit release, then run `python3 scripts/fleet_guard.py --add-headers` and rebuild the pastes; a caller workflow with an inline "with: { }" must change to a block mapping.
