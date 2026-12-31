#!/usr/bin/env bash
# Kit fleet sync: after a kit release, open one sync pull request in each active app and turn on auto-merge, so the
# apps follow the kit with no session per app (the Administrator, 2026-12-10, SME audit decision D5).
# Per app: a fresh clone, sync_baseline.py --apply at the released tag, move_kit_pins.py (pins to @vX.Y; the lock ignores pin refs,
# so there is never a relock), scripts/check.sh --kit-install and --fast, one commit, one push, one pull
# request (lane A: the kit release PRs had the fresh review and the fleet test), then auto-merge with a merge commit.
# --no-auto-merge: the pull requests open, and a person or a session merges each one when it is green.
# Auto-merge waits for the checks that the app's ruleset requires, so a red sync never reaches main; the local fast lane
# result is shown in the pull request (app checks that fail before and after a sync are common). An app already at the version, or with an
# open sync PR for it, is skipped. A pull request over the pr-guard size limit needs the large-change label (you).
# Usage: scripts/sync_fleet.sh <tag vX.Y.Z> [--dry-run] [--no-auto-merge]   (FLEET_APPS overrides the active app list)
#        scripts/sync_fleet.sh --test   (self-test of the tag check, the options and the merge step)
# Prevents: a session per app per release doing the sync, pin and relock by hand (133 such PRs, 2026-12-06 to 12-10).
# Network: github.com (git clone and push of each app) and api.github.com through the gh CLI, REST only.
# Writes: one branch claude/kit-sync-<tag> and one pull request in each app; temporary clones under a mktemp folder.
# Credentials: the gh CLI's and git's own sign-in (push access to the apps).
set -uo pipefail
# fetch_tag REPO TAG: the local tag is the one on origin; else print why and return 1. This clone can hold
# a tag of the same name from before (for example a deleted and remade tag). It stops the sync: it is never moved and never used.
fetch_tag() {
  local want have out
  out=$(git -C "$1" ls-remote --tags origin "refs/tags/$2" 2>&1) || { echo "sync_fleet: cannot read the tags of origin: $out" >&2; return 1; }
  want=$(awk -v r="refs/tags/$2" '$2 == r {print $1}' <<<"$out")
  [ -n "$want" ] || { echo "sync_fleet: tag $2 is not on origin: release it first" >&2; return 1; }
  have=$(git -C "$1" rev-parse -q --verify "refs/tags/$2" || true)
  if [ -n "$have" ] && [ "$have" != "$want" ]; then
    echo "sync_fleet: the local tag $2 (${have:0:8}) is not the tag on origin (${want:0:8}): run git tag -d $2, then try again" >&2; return 1
  fi
  [ -n "$have" ] || git -C "$1" fetch -q --no-tags origin "refs/tags/$2:refs/tags/$2" || { echo "sync_fleet: cannot fetch tag $2" >&2; return 1; }
  git -C "$1" rev-parse -q --verify "refs/tags/$2^{commit}" >/dev/null || { echo "sync_fleet: tag $2 names no commit" >&2; return 1; }
}
# options ARGS: set DRY and AUTO from the words after the tag; return 1 on a word that is no option. A typing error must not merge.
options() {
  DRY=0 AUTO=1
  local w; for w in "$@"; do case "$w" in --dry-run) DRY=1 ;; --no-auto-merge) AUTO=0 ;; *) return 1 ;; esac; done
}
# finish APP REPO NUM FAST: turn on auto-merge for the new pull request, or not (AUTO=0); return 1 when it could not be turned on
finish() {
  if [ "$AUTO" = 0 ]; then echo "$1: PR #$3 opened, no auto-merge: merge it when green (local: $4)"; return 0; fi
  if gh api -X PUT "repos/$2/pulls/$3/ccr/auto_merge" -f merge_method=merge > /dev/null 2>&1 \
     || gh pr merge "$3" -R "$2" --auto --merge > /dev/null 2>&1; then
    echo "$1: PR #$3 opened, auto-merge on (local: $4)"; return 0
  fi
  echo "$1: PR #$3 opened; auto-merge could not be turned on: merge it when green"; return 1
}
# self_test: fetch_tag against a temporary origin (no network); options and finish with a gh of this file that only writes down its call
self_test() {
  # shellcheck disable=SC2046  # one name for each word
  unset $(git rev-parse --local-env-vars)  # a Git hook sets GIT_DIR: with it the sample repos below would be the real one
  local d rc=0; d=$(mktemp -d) || return 1
  # g FOLDER ARGS: git in one of the sample repos, with a fixed identity and no clean-up in the background. A clone can fail on it.
  g() { git -C "$1" -c user.email=t@t -c user.name=t -c commit.gpgsign=false -c tag.gpgsign=false -c maintenance.auto=false -c gc.auto=0 "${@:2}"; }
  git init -q "$d/o" && g "$d/o" commit -q --allow-empty -m a && g "$d/o" tag -a v1.0.0 -m one
  git clone -q "$d/o" "$d/k" && git -C "$d/k" tag -d v1.0.0 >/dev/null
  # want NAME RC TAG: fetch_tag returns RC (0 or 1) for TAG
  want() { local r=0; fetch_tag "$d/k" "$3" >"$d/out" 2>&1 || r=1; if [ "$r" = "$2" ]; then echo "ok   $1"; else echo "FAIL $1: $(cat "$d/out")"; rc=1; fi; }
  want "a tag that only origin has is fetched" 0 v1.0.0
  want "the same tag again passes" 0 v1.0.0
  want "a tag that origin does not have stops" 1 v9.9.9
  g "$d/k" tag v2.0.0
  want "a tag that only this clone has stops" 1 v2.0.0
  g "$d/o" commit -q --allow-empty -m b; g "$d/o" tag -d v1.0.0 >/dev/null; g "$d/o" tag v1.0.0
  want "a local tag that differs from origin stops" 1 v1.0.0
  git -C "$d/k" remote set-url origin "$d/none"
  want "an origin that cannot be read stops" 1 v1.0.0
  # gh ARGS: count the call and do nothing
  gh() { echo call >> "$d/gh"; }
  # merges NAME CALLS ARGS: options takes ARGS, then finish makes CALLS calls of gh
  merges() { : > "$d/gh"; if options "${@:3}" && finish a o/a 1 x > /dev/null && [ "$(grep -c call "$d/gh")" = "$2" ]; then echo "ok   $1"; else echo "FAIL $1"; rc=1; fi; }
  merges "auto-merge is on with no option" 1
  merges "--no-auto-merge turns nothing on" 0 --no-auto-merge
  merges "both options together" 0 --dry-run --no-auto-merge
  if options --no-automerge; then echo "FAIL an unknown option stops"; rc=1; else echo "ok   an unknown option stops"; fi
  unset -f gh
  rm -rf "$d"; [ "$rc" = 0 ] && echo "SYNC-FLEET SELF-TEST PASS"; return "$rc"
}
[ "${1:-}" = --test ] && { self_test; exit $?; }
KIT=$(cd "$(dirname "$0")/.." && pwd)
APPS=${FLEET_APPS:-"anax archon ion kanon schima"}   # active apps; nomos, poros, chrysos are frozen (26-12-08)
OWNER=rhope-ops
TAG=${1:-}
[[ "$TAG" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] && options "${@:2}" || { echo "usage: $0 <tag vX.Y.Z> [--dry-run] [--no-auto-merge]" >&2; exit 2; }
if [ "$AUTO" = 1 ]; then how="auto-merge waits for them"; else how="merge by hand when they are green"; fi
VER=${TAG#v}
command -v gh >/dev/null || { echo "sync_fleet: the gh CLI is missing" >&2; exit 2; }
fetch_tag "$KIT" "$TAG" || exit 2
EMAIL=$(git -C "$KIT" config user.email || true); NAME=$(git -C "$KIT" config user.name || true)
case "${EMAIL,,}" in *@users.noreply.github.com|noreply@github.com|noreply@anthropic.com) ;; *) false ;; esac \
  || { echo "sync_fleet: git user.email must be a GitHub noreply address (AGENTS.md hard rule 3)" >&2; exit 2; }
WORK=$(mktemp -d); K="$WORK/kit"
trap 'git -C "$KIT" worktree remove --force "$K" 2>/dev/null || true; rm -rf "$WORK"' EXIT
git -C "$KIT" worktree add -q --detach "$K" "$TAG^{commit}"
BR="claude/kit-sync-$TAG"; bad=0

body() {   # $1: fast lane result line; $2, $3: x or a space, as the script found them (lock version, pins)
  cat <<EOF
## Summary
Kit sync to $TAG (\`scripts/sync_fleet.sh\`): kit files, the workflow pins @v${VER%.*}, and the lock.

## Acceptance criteria
- [$2] \`.check.lock\` version is $VER.
- [$3] Every kit workflow caller pins @v${VER%.*}.
- [ ] The checks that the ruleset requires pass ($how).

Local \`scripts/check.sh --fast\` after the sync: $1

Lane A: a sync of a released kit tag (AGENTS.md Defaults 11; kit-update step 8). The kit release had the fresh review and the fleet test.

Review: kit release $TAG (fresh review in the kit PRs), 0 findings (0 fixed)
EOF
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

for app in $APPS; do
  repo="$OWNER/$app"; d="$WORK/$app"
  if ! open=$(ghr "repos/$repo/pulls?state=open&head=$OWNER:$BR" --jq '.[].number'); then
    echo "$app: FAIL cannot read open PRs (GitHub error above)"; bad=1; continue
  fi
  if [ -n "$open" ]; then
    echo "$app: skip (open PR for $BR)"; continue
  fi
  git clone -q --depth 50 "https://github.com/$repo" "$d" || { echo "$app: FAIL clone"; bad=1; continue; }
  have=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1])).get("version",""))' "$d/.check.lock" 2>/dev/null || true)
  [ "${have%$'\r'}" = "$VER" ] && { echo "$app: skip (already $VER)"; continue; }
  (
    cd "$d" || exit 1
    git checkout -q -b "$BR"
    git config user.email "$EMAIL"; git config user.name "$NAME"
    python3 "$K/scripts/sync_baseline.py" --apply --baseline "$K" > "$WORK/$app.sync.txt" 2>&1 || { echo "sync failed"; exit 1; }
    python3 "$KIT/scripts/move_kit_pins.py" . | grep 'not placed' || [ "${PIPESTATUS[0]}" = 0 ] || { echo "pin move failed"; exit 1; }   # the lock ignores pin refs: no relock
    bash scripts/check.sh --kit-install > "$WORK/$app.install.txt" 2>&1 < /dev/null || { echo "kit install failed"; exit 1; }
    timeout 1200 bash scripts/check.sh --fast < /dev/null > "$WORK/$app.fast.txt" 2>&1; echo "rc=$?" >> "$WORK/$app.fast.txt"
    git add -A && git commit -q -m "Kit sync to $TAG" -m "scripts/sync_fleet.sh in the kit" || { echo "nothing to commit"; exit 1; }
  ) > "$WORK/$app.log" 2>&1; rc=$?
  grep 'not placed' "$WORK/$app.log" | sed "s/^/$app: /"
  [ "$rc" = 0 ] || { echo "$app: FAIL $(tail -1 "$WORK/$app.log")"; bad=1; continue; }
  fast=$(grep -E '^CHECK (PASS|FAIL)' "$WORK/$app.fast.txt" | tail -1); fast=${fast:-no CHECK line}
  have="$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1])).get("version",""))' "$d/.check.lock" 2>/dev/null)"
  lockv=" "; [ "${have%$'\r'}" = "$VER" ] && lockv=x
  pins=x; grep -hE 'uses:.*rhope-ops/archimedes_lever/\.github/workflows/' "$d"/.github/workflows/*.y*ml 2>/dev/null \
    | grep -vqE "@v${VER%.*}([\"' ]|$)" && pins=" "
  if [ "$DRY" = 1 ]; then echo "$app: dry run (local: $fast; would open a PR; $how)"; continue; fi
  git -C "$d" -c push.negotiate=true push -q -u origin "$BR" > "$WORK/$app.push.txt" 2>&1 \
    || { echo "$app: FAIL push ($(tail -1 "$WORK/$app.push.txt"))"; bad=1; continue; }
  num=$(gh api "repos/$repo/pulls" -f title="Kit sync to $TAG" -f head="$BR" -f base=main \
        -f body="$(body "$fast" "$lockv" "$pins")" --jq .number 2>/dev/null) || { echo "$app: FAIL open PR"; bad=1; continue; }
  finish "$app" "$repo" "$num" "$fast" || bad=1
done
exit $bad
