#!/usr/bin/env bash
# Writer check-in (one writer per repo; the Administrator, 2026-12-07). Run it at session start, before you write.
# Lists the open pull requests and the branches of each agent prefix (claude/, antigravity/, gemini/) per repo,
# and warns when another branch's open pull request touches a file that the current branch changes.
# The rule it supports (.agents/rules/git-and-prs.md "One writer per repo"): claim a repo with a draft PR before you
# write, push a branch within 15 minutes of starting, and never hold work only in a VM.
# Usage:
#   bash scripts/writer_check.sh                 this repo
#   bash scripts/writer_check.sh --fleet         every fleet repo: "fleet_repos" of kit.config.json (the kit clone)
#   bash scripts/writer_check.sh OWNER/REPO ...  the named repos
# Exit: 1 when an older open PR (or any open PR, when this branch has none yet) touches a file this branch changes (a WARN line names each overlap), else 0. A file with a
# merge driver in .gitattributes (merge=rows) never counts. It exits 0 when it cannot list the open PRs; it exits 1 (a WARN line) when it cannot read the files of one PR.
# The pre-push hook runs it on a push of a non-default branch and warns on exit 1; the push goes on (the Administrator, 2026-12-16).
# Prevents: two agents write the same repo or the same files at once, and one overwrites or conflicts with the other
# Network: api.github.com through the gh CLI, REST only (read-only: pull requests, files, branches). REST, because
# Claude cloud sessions refuse GraphQL (gh pr list, gh repo view), so the GraphQL version never ran there.
# Writes: none.
# Credentials: the gh CLI's own sign-in (read access to the repos).
set -uo pipefail

PREFIXES="claude/ antigravity/ gemini/"
rc=0

# mine_files: the files the current branch changes against origin's default branch, plus uncommitted changes, less the
# files with a merge driver in .gitattributes (two writers of those merge cleanly).
mine_files() {
  local base top drv
  base=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || echo origin/main)
  top=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
  drv=$(awk '/merge=/ {print $1}' "$top/.gitattributes" 2>/dev/null)
  { git diff --name-only "$base"...HEAD 2>/dev/null; git diff --name-only HEAD 2>/dev/null; } | sort -u \
    | { if [ -n "$drv" ]; then grep -vxF -f <(printf '%s\n' "$drv"); else cat; fi; } || true
}

# self_repo: OWNER/REPO of the remote "origin" (github.com, https or ssh), or nothing.
self_repo() {
  git remote get-url origin 2>/dev/null | sed -E -n 's#^(https://([^@/]+@)?github\.com/|git@github\.com:|ssh://git@github\.com/)([^/]+/[^/]+)$#\3#p' \
    | sed -E 's#\.git$##'
}

# agent_of BRANCH: print the agent prefix of a branch name, or "other".
agent_of() {
  local p
  for p in $PREFIXES; do
    case "$1" in "$p"*) echo "${p%/}"; return ;; esac
  done
  echo other
}

# ghr ARGS: gh api ARGS with up to 3 tries on a GitHub 5xx or a network error; after that it prints the error and
# returns 1, so a caller never takes a failed call for an empty answer (2026-12-10: a 503 was read as "no PR").
ghr() {
  local i out err; err=$(mktemp)
  for i in 1 2 3; do
    if out=$(gh api "$@" 2>"$err"); then rm -f "$err"; printf '%s\n' "$out"; return 0; fi
    grep -qiE 'HTTP 5[0-9][0-9]|timeout|connection reset|connection refused|error connecting|no such host|unexpected EOF' "$err" || break
    [ "$i" -lt 3 ] && sleep $((i * 5))
  done
  sed 's/^/   gh: /' "$err" >&2; rm -f "$err"; return 1
}

# report REPO [MINE_FILE_LIST]: print the open PRs and agent branches of REPO; with a file list, warn on overlaps.
report() {
  local repo="$1" mine="${2:-}" here prs heads branches num head draft files b agent overlap own
  here=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
  echo "== $repo"
  if ! prs=$(ghr "repos/$repo/pulls?state=open&per_page=100" --paginate --jq '.[] | [.number, .head.ref, .draft] | @tsv'); then
    echo "   cannot read $repo (gh sign-in or access)"; return
  fi
  own=$(awk -F'\t' -v h="$here" '$2 == h {print $1; exit}' <<<"$prs")
  while IFS=$'\t' read -r num head draft; do
    [ -n "$num" ] || continue
    agent=$(agent_of "$head")
    echo "   PR #$num  $agent  $head$([ "$draft" = true ] && echo '  (draft)')"
    [ -n "$mine" ] && [ "$head" != "$here" ] || continue
    # First claim wins: a PR opened after this branch's own PR does not block it (else two writers block each other).
    [ -n "$own" ] && [ "$num" -gt "$own" ] && continue
    # A kit sync PR (scripts/sync_fleet.sh) waits for its checks; it never blocks other work.
    case "$head" in claude/kit-sync-*) continue ;; esac
    # A PR stacked below this branch (its head is an ancestor of HEAD) is this work, not another writer.
    git merge-base --is-ancestor "origin/$head" HEAD 2>/dev/null && continue
    if ! files=$(ghr "repos/$repo/pulls/$num/files?per_page=100" --paginate --jq '.[].filename'); then
      echo "WARN  cannot read the files of PR #$num ($head): overlap not checked."
      rc=1; continue
    fi
    overlap=$(comm -12 <(printf '%s\n' "$mine") <(printf '%s\n' "$files" | sort -u) | head -n 5 | paste -sd, -)
    if [ -n "$overlap" ]; then
      echo "WARN  PR #$num ($agent, $head) touches files this branch changes: $overlap. Coordinate before you write: wait for it to merge, then merge main."
      rc=1
    fi
  done <<<"$prs"
  heads=$(cut -f2 <<<"$prs")
  branches=$(gh api "repos/$repo/branches?per_page=100" --jq '.[].name' 2>/dev/null)
  for b in $branches; do
    agent=$(agent_of "$b")
    [ "$agent" = other ] && continue
    grep -qxF -- "$b" <<<"$heads" && continue
    echo "   branch without PR  $agent  $b"
  done
}

command -v gh >/dev/null || { echo "writer check: the gh CLI is missing (https://cli.github.com)"; exit 0; }
self=$(self_repo)
if [ "${1:-}" = "--fleet" ]; then
  # The fleet list has one home: "fleet_repos" of kit.config.json (kit only, not synced; scripts/kit_config.py).
  config="$(git rev-parse --show-toplevel 2>/dev/null || pwd)/kit.config.json"
  [ -f "$config" ] || { echo "writer check: --fleet needs kit.config.json: run it in the kit clone, or name OWNER/REPO"; exit 0; }
  fleet=$(python3 -I -c 'import json, sys; print("\n".join(json.load(open(sys.argv[1], encoding="utf-8")).get("fleet_repos", [])))' "$config" 2>/dev/null) \
    || { echo "writer check: cannot read fleet_repos from $config (python3 and a JSON list are needed)"; exit 0; }
  for r in ${fleet//$'\r'/}; do  # Python on Windows ends a line with CR LF
    if [ "$r" = "$self" ]; then report "$r" "$(mine_files)"; else report "$r"; fi
  done
elif [ $# -gt 0 ]; then
  for r in "$@"; do report "$r"; done
else
  [ -n "$self" ] || { echo "writer check: no GitHub repo here"; exit 0; }
  report "$self" "$(mine_files)"
fi
echo "Rule: claim with a draft PR before you write; push within 15 minutes; never hold work only in a VM."
exit "$rc"
