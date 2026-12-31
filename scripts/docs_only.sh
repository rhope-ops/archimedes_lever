#!/usr/bin/env bash
# The one docs-only detector of the pull-request workflows (plan docs/plans/2026-12-17-simple-fleet-checks.md, PR 3).
# Prints "true" when every changed file is a .md under docs/ or .agents/rules/, an image (png, jpg, gif, webp) under
# docs/, or README.md, LICENSE or go.md at the root, and none is under docs/brand, docs/account-skills, docs/templates or
# docs/rules; else "false". Fail safe: no files or a git error prints "false".
# Also "false" when a .ps1 or .psm1 file of the base names a changed file on a line that is not a # comment.
# The name is its file name, or "*." and its extension. In a test file also '.md' or \.md$. A suite can read that file, and only the job ps51 runs the
# suites. The base is enough: a docs-only change has no PowerShell file, so the merged tree has those of the base.
# go.md alone (the Administrator, 2026-12-30: a person starts each round from it, so a correction must land fast) is "true"
# also when a PowerShell file names it. It must be a normal file on HEAD, not a link or a deleted file. The job local-checks
# then checks its text, its round (scripts/check_round.py) and its content. One more changed file ends this short path.
# Not found: a name that a script builds from parts. Also a script that reads a folder (gci docs -Recurse, docs/plan-*), and
# product code that picks files by the extension '.md'.
# The workflows run the copy from the pull-request base (the kit commit of the base .check.lock, else the base commit),
# never the copy in the pull request. scripts/check.sh holds the same path rule for local runs (docs_only_ci_test.py checks it).
# Usage: bash docs_only.sh BASE HEAD   (the files of git diff BASE...HEAD; the file list goes to stderr)
# Prevents: a pull request that changes code or rule files, or a file that a PowerShell suite reads, and still skips the
# heavy CI steps.
# Network: none. Writes: nothing. Credentials: none.
set -uo pipefail
if [ $# -ne 2 ] || [ -z "$1" ] || [ -z "$2" ]; then echo "usage: docs_only.sh BASE HEAD" >&2; echo false; exit 0; fi
if ! files="$(git diff --name-only --no-renames "$1...$2")" || [ -z "$files" ]; then echo false; exit 0; fi
printf '  %s\n' "$files" >&2
if [ "$files" = go.md ]; then
  case "$(git ls-tree "$2" -- go.md)" in "100644 blob "*) echo true ;; *) echo false ;; esac
  exit 0
fi
base="$1"
# read_by_ps TEXT OPTION PATH...: 0 when a PowerShell file of the base has TEXT on a line that is not a comment, or when
# git fails; 1 when none has it. OPTION: how git grep reads TEXT.
read_by_ps() {
  local text="$1" how="$2" out rc; shift 2
  out="$(git grep -hi "$how" -e "$text" "$base" -- "$@")"; rc=$?
  if [ "$rc" -gt 1 ]; then return 0; fi
  [ -n "$out" ] && grep -Evq '^[[:space:]]*#' <<<"$out"
}
all=('*.ps1' '*.psm1') tests=('tests/*.ps1' 'tests/*.psm1' ':(icase)*test*.ps1')
if ! grep -Evq '^((docs/|\.agents/rules/).*\.md|docs/.*\.(png|jpe?g|gif|webp)|README\.md|LICENSE|go\.md)$' <<<"$files" \
   && ! grep -Eq '^docs/(brand|account-skills|templates|rules)/' <<<"$files"; then
  while IFS= read -r f; do
    if read_by_ps "${f##*/}" -wF "${all[@]}" || { [[ "$f" == *.* ]] && read_by_ps "*.${f##*.}" -F "${all[@]}"; } \
       || { [[ "$f" == *.md ]] && read_by_ps "['\"]\\.md['\"]|\\\\\\.md([\$'\"]|\$)" -E "${tests[@]}"; }; then
      echo "  a PowerShell file names ${f##*/}: full run" >&2; echo false; exit 0
    fi
  done <<<"$files"
  echo true
else echo false; fi
