#!/usr/bin/env bash
# The one docs-only detector of the pull-request workflows (plan docs/plans/2026-12-17-simple-fleet-checks.md, PR 3).
# Prints "true" when every changed file is a .md under docs/ or .agents/rules/, an image (png, jpg, gif, webp) under
# docs/, or README.md, LICENSE or go.md at the root, and none is under docs/brand, docs/account-skills, docs/templates or
# docs/rules; else "false". Fail safe: no files or a git error prints "false".
# Also "false" when a .ps1 or .psm1 file of the base names a changed file. A # comment does not count.
# A help block does not count too: a line with only "<#" up to a line with only "#>", with no other "<#" or "#>" inside.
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
#        bash docs_only.sh --since-pass BASE HEAD CHECK   prints the newest commit of the pull request before HEAD where the
#        required check CHECK passed and since which only documents changed (the rule above); else nothing. That commit must
#        hold all of BASE. It must also hold the main of the checked-out merge commit. Then CHECK tested the code of HEAD.
#        reusable-ps51.yml skips the heavy steps then (2026-12-30). A project's own local checks read other files, so they run.
# Prevents: a pull request that changes code or rule files, or a file that a PowerShell suite reads, and still skips the
# heavy CI steps.
# Network: none; --since-pass: api.github.com (reads the check runs of a commit). Writes: nothing.
# Credentials: --since-pass: GH_TOKEN (checks: read). With no token or no answer it prints nothing, so the run is full.
set -uo pipefail
if [ "${1:-}" = --since-pass ]; then
  [ $# -eq 4 ] && [ -n "$2" ] && [ -n "$3" ] && [ -n "${GH_TOKEN:-}" ] && [ -n "${GITHUB_REPOSITORY:-}" ] || exit 0
  # A light run of a draft (draft_fast) must not have the name of the required check: the caller names its job "draft" then.
  for f in "$2" "$3"; do
    for w in $(git grep -lE '^[[:space:]]*draft_fast:[[:space:]]*true' "$f" -- .github/workflows); do
      git show "$w" | grep "&& 'draft' || 'runner'" >/dev/null || exit 0
    done
  done
  main="$2"; [ "$(git rev-parse -q --verify HEAD^2 2>/dev/null)" != "$(git rev-parse "$3")" ] || main="$(git rev-parse HEAD^1)"
  while IFS= read -r c; do
    git merge-base --is-ancestor "$2" "$c" && git merge-base --is-ancestor "$main" "$c" || exit 0   # tested with another main
    [ "$(bash "$0" "$c" "$3" 2>/dev/null)" = true ] || exit 0   # an older commit has these files in its difference too
    runs="$(curl -fsS --max-time 20 -H "Authorization: Bearer $GH_TOKEN" -H 'Accept: application/vnd.github+json' \
      "${GITHUB_API_URL:-https://api.github.com}/repos/$GITHUB_REPOSITORY/commits/$c/check-runs?app_id=15368&filter=latest&check_name=${4// /%20}")" \
      || { echo "NOTE  the check runs of $c could not be read (the caller gives checks: read?): full run" >&2; exit 0; }
    said="$(grep -Eo '"conclusion": *("[a-z_]*"|null)' <<<"$runs" | sed 's/.*: *//' | sort -u)"
    if [ "$said" = '"success"' ]; then echo "$c"; exit 0; fi
  done < <(git rev-list --first-parent --max-count=20 "$3" "^$2" | tail -n +2)
  exit 0
fi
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
  local text="$1" how="$2" names rc f out; shift 2
  names="$(git -c core.quotePath=false grep -li "$how" -e "$text" "$base" -- "$@")"; rc=$?
  if [ "$rc" -gt 1 ]; then return 0; fi
  while IFS= read -r f; do   # "BASE:path"
    [ -n "$f" ] || continue
    git cat-file -e "$f" 2>/dev/null || return 0   # a name that git prints in quotes
    out="$(git show "$f" | no_help | grep -i "$how" -e "$text")"
    if [ -n "$out" ] && grep -Evq '^[[:space:]]*#' <<<"$out"; then return 0; fi
  done <<<"$names"
  return 1
}
# no_help: a PowerShell file without its help blocks. A block with no end, or with other text beside its end, stays.
no_help() {
  awk '{ line = $0; sub(/\r$/, "", line) }
    !skip && line ~ /^[[:space:]]*<#[[:space:]]*$/ { skip = 1; kept = "" }
    skip && kept != "" && line ~ /<#/ { bad = 1 }
    skip { kept = kept $0 "\n"
      if (line ~ /#>/) { if (bad || line !~ /^[[:space:]]*#>[[:space:]]*$/) printf "%s", kept; skip = bad = 0 }
      next }
    { print }
    END { if (skip) printf "%s", kept }'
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
