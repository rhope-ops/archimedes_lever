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
# Exit: 0 always (it informs; it does not block); a WARN line names each overlap.
# Prevents: two agents write the same repo or the same files at once, and one overwrites or conflicts with the other
# Network: api.github.com through the gh CLI (read-only: pull requests, files, branches).
# Writes: none.
# Credentials: the gh CLI's own sign-in (read access to the repos).
set -uo pipefail

PREFIXES="claude/ antigravity/ gemini/"

# mine_files: the files the current branch changes against origin's default branch, plus uncommitted changes.
mine_files() {
  local base
  base=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || echo origin/main)
  { git diff --name-only "$base"...HEAD 2>/dev/null; git diff --name-only HEAD 2>/dev/null; } | sort -u
}

# agent_of BRANCH: print the agent prefix of a branch name, or "other".
agent_of() {
  local p
  for p in $PREFIXES; do
    case "$1" in "$p"*) echo "${p%/}"; return ;; esac
  done
  echo other
}

# report REPO [MINE_FILE_LIST]: print the open PRs and agent branches of REPO; with a file list, warn on overlaps.
report() {
  local repo="$1" mine="${2:-}" here prs heads branches num head draft files b agent overlap
  here=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
  echo "== $repo"
  if ! prs=$(gh pr list -R "$repo" --state open --limit 100 --json number,headRefName,isDraft,files \
      --jq '.[] | [.number, .headRefName, .isDraft, ([.files[].path] | join(","))] | @tsv' 2>/dev/null); then
    echo "   cannot read $repo (gh sign-in or access)"; return
  fi
  while IFS=$'\t' read -r num head draft files; do
    [ -n "$num" ] || continue
    agent=$(agent_of "$head")
    echo "   PR #$num  $agent  $head$([ "$draft" = true ] && echo '  (draft)')"
    [ -n "$mine" ] && [ "$head" != "$here" ] || continue
    # A PR stacked below this branch (its head is an ancestor of HEAD) is this work, not another writer.
    git merge-base --is-ancestor "origin/$head" HEAD 2>/dev/null && continue
    overlap=$(comm -12 <(printf '%s\n' "$mine") <(tr ',' '\n' <<<"$files" | sort -u) | head -n 5 | paste -sd, -)
    [ -n "$overlap" ] && echo "WARN  PR #$num ($agent, $head) touches files this branch changes: $overlap. Coordinate before you write."
  done <<<"$prs"
  heads=$(cut -f2 <<<"$prs")
  branches=$(gh api "repos/$repo/branches?per_page=100" --paginate --jq '.[].name' 2>/dev/null)
  for b in $branches; do
    agent=$(agent_of "$b")
    [ "$agent" = other ] && continue
    grep -qxF -- "$b" <<<"$heads" && continue
    echo "   branch without PR  $agent  $b"
  done
}

command -v gh >/dev/null || { echo "writer check: the gh CLI is missing (https://cli.github.com)"; exit 0; }
self=$(gh repo view --json nameWithOwner --jq .nameWithOwner 2>/dev/null || echo "")
if [ "${1:-}" = "--fleet" ]; then
  # The fleet list has one home: "fleet_repos" of kit.config.json (kit only, not synced; scripts/kit_config.py).
  config="$(git rev-parse --show-toplevel 2>/dev/null || pwd)/kit.config.json"
  [ -f "$config" ] || { echo "writer check: --fleet needs kit.config.json: run it in the kit clone, or name OWNER/REPO"; exit 0; }
  fleet=$(python3 -I -c 'import json, sys; print("\n".join(json.load(open(sys.argv[1], encoding="utf-8")).get("fleet_repos", [])))' "$config" 2>/dev/null) \
    || { echo "writer check: cannot read fleet_repos from $config (python3 and a JSON list are needed)"; exit 0; }
  for r in $fleet; do
    if [ "$r" = "$self" ]; then report "$r" "$(mine_files)"; else report "$r"; fi
  done
elif [ $# -gt 0 ]; then
  for r in "$@"; do report "$r"; done
else
  [ -n "$self" ] || { echo "writer check: no GitHub repo here"; exit 0; }
  report "$self" "$(mine_files)"
fi
echo "Rule: claim with a draft PR before you write; push within 15 minutes; never hold work only in a VM."
exit 0
