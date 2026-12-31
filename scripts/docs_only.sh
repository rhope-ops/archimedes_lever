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
#        bash docs_only.sh --list WITH         prints the list of the files of HEAD that a run tests. Its first line: the time and WITH,
#        the conditions that the files do not show (inputs, Windows build).
#        bash docs_only.sh --since LIST WITH   true when HEAD has the files of LIST, or when only documents differ. LIST is what a green run
#        tested. It counts for 24 hours, with the same WITH. No exception for go.md here. reusable-ps51.yml skips the heavy steps then
#        (2026-12-30; plan docs/plans/2026-12-30-tested-files.md). A project's own local checks read other files, so they run.
# Prevents: a pull request that changes code or rule files, or a file that a PowerShell suite reads, and still skips the
# heavy CI steps.
#        bash docs_only.sh --parts BASE HEAD   prints "full", or "parts: " and what changed: the parts and the test files. The base has
#        tests/parts.gitattributes ("path part=<names>"; the last line that matches counts; "none": no test file reads it). The app's test
#        runner gets the words as CHECK_PARTS. Any doubt prints "full" (2026-12-30; plan docs/plans/2026-12-30-changed-parts.md).
# Network: none.
# Writes: nothing (--parts: a temporary folder).
# Credentials: none.
set -uo pipefail
# tree: the files of HEAD, one line each: mode, kind, hash, path.
tree() { git -c core.quotePath=true ls-tree -r --full-tree HEAD; }
if [ "${1:-}" = --list ]; then
  now="$(tree)" && [ -n "$now" ] || exit 1
  printf '%s %s\n%s\n' "$(date +%s)" "${2:-}" "$now"
  exit 0
elif [ "${1:-}" = --parts ]; then
  # full REASON: every test runs.
  full() { echo "  all tests: $1" >&2; echo full; exit 0; }
  # shellcheck disable=SC2046  # the names are words
  unset $(git rev-parse --local-env-vars)  # a Git hook sets GIT_DIR: with it "git init" below would change the real repo
  [ $# -eq 3 ] && [ -n "$2" ] && [ -n "$3" ] || full "usage: docs_only.sh --parts BASE HEAD"
  list="$(git show "$2:tests/parts.gitattributes" 2>/dev/null)" && [ -n "$list" ] || full "the base has no tests/parts.gitattributes"
  # An older main-checks.yml skips the night after a pull request that ran only some tests.
  night="$(git show "$2:.github/workflows/main-checks.yml" 2>/dev/null)"
  [[ "$night" == *tests/parts.gitattributes* ]] || full "main-checks.yml of the base does not know the list"
  from="$(git merge-base "$2" "$3")" && files="$(git -c core.quotePath=true diff --name-only --no-renames "$from" "$3")" && [ -n "$files" ] || full "no changed files"
  hit="$(grep -E '^"|[[:space:]]|^(\.github/|\.check\.lock$|toolchain\.json$|tests/parts\.gitattributes$)|^scripts/[^/]*\.lock\.json$' <<<"$files")" && full "${hit%%$'\n'*} changed"
  # The round that a person has now: go.md with a "## Round" heading, and no visible "You have no test round". Its version is each round
  # heading, build and script name. A pull request that does not change go.md can meet a newer one on the base, so that one counts then.
  # page COMMIT: go.md without its hidden comments. version COMMIT: what makes it another round. open_round COMMIT: 0 when a round is open.
  page() { git show "$1:go.md" 2>/dev/null | tr -d '\r' | awk '{ s = $0; out = ""
    while (s != "") { if (hide) { i = index(s, "-->"); if (!i) break; hide = 0; s = substr(s, i + 3) }
      else { i = index(s, "<!--"); if (!i) { out = out s; break }; out = out substr(s, 1, i - 1); hide = 1; s = substr(s, i + 4) } }
    print out }'; }
  # version: the headings of the round, the builds and the scripts
  version() { page "$1" | grep -oE '^## Round.*|build[^0-9a-f]{0,4}[0-9a-f]{8}|[A-Za-z0-9_./-]+\.txt' | LC_ALL=C sort -u; }
  now="$2"; grep -qx 'go\.md' <<<"$files" && now="$3"
  # open_round: any doubt = open
  open_round() { local text; text="$(page "$1")"; grep -q '^## Round' <<<"$text" && ! grep -qiE 'you have no ([a-z]+ )?round' <<<"$text"; }
  if open_round "$now"; then
    if [ "$now" = "$3" ] && { ! open_round "$from" || [ "$(version "$from")" != "$(version "$3")" ]; }; then full "a round is open, and go.md starts it or changes its version"; fi
    if grep -qE '(^|/)paste/|^rounds/' <<<"$files"; then full "a round is open, and its script changes"; fi
  fi
  tmp="$(mktemp -d)" && git init -q "$tmp" && printf '%s\n' "$list" >"$tmp/.gitattributes" || full "no temporary folder"
  trap 'rm -rf "$tmp"' EXIT
  words="" count=0
  while IFS= read -r -d '' f && IFS= read -r -d '' _ && IFS= read -r -d '' v; do
    count=$((count + 1))
    if [[ "$f" =~ ^tests/(.*/)?(Test-[^/]*|[^/]*\.Tests)\.ps1$ ]]; then
      git cat-file -e "$3:$f" 2>/dev/null || full "$f is deleted or has a new name"
      words+="$f"$'\n'; continue
    fi
    case "$v" in unspecified | set | unset | '') full "$f is not in the list" ;; esac
    [[ "$v" =~ ^[a-z0-9-]+(,[a-z0-9-]+)*$ ]] || full "the part of $f is not a name"
    echo "  $f: $v" >&2
    [ "$v" = none ] || words+="${v//,/$'\n'}"$'\n'
  done < <(tr '\n' '\0' <<<"$files" | git -C "$tmp" check-attr -z --stdin part)
  [ "$count" -eq "$(wc -l <<<"$files")" ] || full "git check-attr gave no answer for each file"
  echo "parts: $(printf '%s' "${words:-none}" | LC_ALL=C sort -u | paste -sd ' ' -)"
  exit 0
elif [ "${1:-}" = --since ]; then
  if [ $# -ne 3 ] || ! first="$(head -n 1 "$2")" || ! was="$(tail -n +2 "$2")" || ! now="$(tree)"; then echo false; exit 0; fi
  at="${first%% *}"
  if [ -z "$was" ] || [ -z "$now" ] || [ "$first" != "$at $3" ] || [[ ! "$at" =~ ^[0-9]{10}$ ]]; then echo false; exit 0; fi
  age=$(($(date +%s) - at))
  if [ "$age" -lt 0 ] || [ "$age" -gt 86400 ]; then echo false; exit 0; fi
  lines="$(LC_ALL=C comm -3 <(LC_ALL=C sort <<<"$was") <(LC_ALL=C sort <<<"$now"))" || { echo false; exit 0; }
  if [ -z "$lines" ]; then echo true; exit 0; fi
  tab=$'\t'
  if grep -Evq "^$tab?100644 blob [0-9a-f]{40}$tab" <<<"$lines"; then echo false; exit 0; fi   # a link, a program or a damaged line
  files="$(sed -E "s/^$tab?100644 blob [0-9a-f]{40}$tab//" <<<"$lines" | sort -u)"; set -- HEAD HEAD
  printf '  %s\n' "$files" >&2
else
  if [ $# -ne 2 ] || [ -z "$1" ] || [ -z "$2" ]; then echo "usage: docs_only.sh BASE HEAD" >&2; echo false; exit 0; fi
  if ! files="$(git diff --name-only --no-renames "$1...$2")" || [ -z "$files" ]; then echo false; exit 0; fi
  printf '  %s\n' "$files" >&2
  if [ "$files" = go.md ]; then
    case "$(git ls-tree "$2" -- go.md)" in "100644 blob "*) echo true ;; *) echo false ;; esac
    exit 0
  fi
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
    out="$(git show "$f")" || return 0
    # A here-string can hold the marks of a help block: such a file stays whole.
    if [[ "$out" != *"@'"* && "$out" != *'@"'* ]]; then out="$(no_help <<<"$out")" || return 0; fi
    out="$(grep -i "$how" -e "$text" <<<"$out")"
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
