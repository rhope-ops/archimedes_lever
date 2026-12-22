#!/usr/bin/env bash
# The one docs-only detector of the pull-request workflows (plan docs/plans/2026-12-17-simple-fleet-checks.md, PR 3).
# Prints "true" when every changed file is a .md under docs/ or .agents/rules/, an image (png, jpg, gif, webp) under
# docs/, or README.md, LICENSE or go.md at the root, and none is under docs/brand, docs/account-skills, docs/templates or
# docs/rules; else "false". Fail safe: no files or a git error prints "false".
# Also "false" when a .ps1 or .psm1 file of the base or the head names a changed file (its file name, or "*." and its
# extension) on a line that is not a # comment: a suite can read that file, and only the job ps51 runs the suites. A name
# that a script builds from parts is not found.
# The workflows run the copy from the pull-request base (the kit commit of the base .check.lock, else the base commit),
# never the copy in the pull request. scripts/check.sh holds the same path rule for local runs (docs_only_ci_test.py checks it).
# Usage: bash docs_only.sh BASE HEAD   (the files of git diff BASE...HEAD; the file list goes to stderr)
# Prevents: a pull request that changes code or rule files, or a file that a PowerShell suite reads, and still skips the
# heavy CI steps.
# Network: none. Writes: nothing. Credentials: none.
set -uo pipefail
if [ $# -ne 2 ] || [ -z "$1" ] || [ -z "$2" ]; then echo "usage: docs_only.sh BASE HEAD" >&2; echo false; exit 0; fi
if ! files="$(git -c core.quotePath=false diff --name-only --no-renames "$1...$2")" || [ -z "$files" ]; then echo false; exit 0; fi
printf '  %s\n' "$files" >&2
base="$1" head="$2"
# read_by_ps TEXT [GIT GREP OPTIONS]: 0 when a PowerShell file of the base or the head has TEXT on a line that is not a
# comment, or when git fails; 1 when none has it.
read_by_ps() {
  local text="$1" out rc; shift
  out="$(git grep -hiF "$@" -e "$text" "$base" "$head" -- '*.ps1' '*.psm1')"; rc=$?
  if [ "$rc" -gt 1 ]; then return 0; fi
  [ -n "$out" ] && grep -Evq '^[[:space:]]*#' <<<"$out"
}
if ! grep -Evq '^((docs/|\.agents/rules/).*\.md|docs/.*\.(png|jpe?g|gif|webp)|README\.md|LICENSE|go\.md)$' <<<"$files" \
   && ! grep -Eq '^docs/(brand|account-skills|templates|rules)/' <<<"$files"; then
  while IFS= read -r f; do
    if read_by_ps "${f##*/}" -w || { [[ "$f" == *.* ]] && read_by_ps "*.${f##*.}"; }; then
      echo "  a PowerShell file names ${f##*/}: full run" >&2; echo false; exit 0
    fi
  done <<<"$files"
  echo true
else echo false; fi
