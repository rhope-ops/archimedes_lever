#!/usr/bin/env bash
# Kit fleet sync: after a kit release, open one sync pull request in each active app and turn on auto-merge, so the
# apps follow the kit with no session per app (the Administrator, 2026-12-10, SME audit decision D5).
# Per app: a fresh clone, sync_baseline.py --apply at the released tag, move_kit_pins.py (pins to @vX.Y; the lock ignores pin refs,
# so there is never a relock), scripts/check.sh --kit-install and --fast, one commit, one push, one pull
# request (lane A: the kit release PRs had the fresh review and the fleet test), then auto-merge with a merge commit.
# Auto-merge waits for the checks that the app's ruleset requires, so a red sync never reaches main; the local fast lane
# result is shown in the pull request (app checks that fail before and after a sync are common). An app already at the version, or with an
# open sync PR for it, is skipped. A pull request over the pr-guard size limit needs the large-change label (you).
# Usage: scripts/sync_fleet.sh <tag vX.Y.Z> [--dry-run]   (FLEET_APPS overrides the active app list)
# Prevents: a session per app per release doing the sync, pin and relock by hand (133 such PRs, 2026-12-06 to 12-10).
# Network: github.com (git clone and push of each app) and api.github.com through the gh CLI, REST only.
# Writes: one branch claude/kit-sync-<tag> and one pull request in each app; temporary clones under a mktemp folder.
# Credentials: the gh CLI's and git's own sign-in (push access to the apps).
set -uo pipefail
KIT=$(cd "$(dirname "$0")/.." && pwd)
APPS=${FLEET_APPS:-"anax archon ion kanon schima"}   # active apps; nomos, poros, chrysos are frozen (26-12-08)
OWNER=rhope-ops
TAG=${1:-}; DRY=0; [ "${2:-}" = --dry-run ] && DRY=1
[[ "$TAG" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "usage: $0 <tag vX.Y.Z> [--dry-run]" >&2; exit 2; }
VER=${TAG#v}
command -v gh >/dev/null || { echo "sync_fleet: the gh CLI is missing" >&2; exit 2; }
git -C "$KIT" fetch -q origin "refs/tags/$TAG:refs/tags/$TAG" 2>/dev/null || true
git -C "$KIT" rev-parse -q --verify "$TAG^{commit}" >/dev/null || { echo "sync_fleet: tag $TAG not found: release it first" >&2; exit 2; }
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
- [ ] The checks that the ruleset requires pass (auto-merge waits for them).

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
  [ "$have" = "$VER" ] && { echo "$app: skip (already $VER)"; continue; }
  (
    cd "$d" || exit 1
    git checkout -q -b "$BR"
    git config user.email "$EMAIL"; git config user.name "$NAME"
    python3 "$K/scripts/sync_baseline.py" --apply --baseline "$K" > "$WORK/$app.sync.txt" 2>&1 || { echo "sync failed"; exit 1; }
    python3 "$KIT/scripts/move_kit_pins.py" . > /dev/null || { echo "pin move failed"; exit 1; }   # the lock ignores pin refs: no relock
    bash scripts/check.sh --kit-install > "$WORK/$app.install.txt" 2>&1 < /dev/null || { echo "kit install failed"; exit 1; }
    timeout 1200 bash scripts/check.sh --fast < /dev/null > "$WORK/$app.fast.txt" 2>&1; echo "rc=$?" >> "$WORK/$app.fast.txt"
    git add -A && git commit -q -m "Kit sync to $TAG" -m "scripts/sync_fleet.sh in the kit" || { echo "nothing to commit"; exit 1; }
  ) > "$WORK/$app.log" 2>&1 || { echo "$app: FAIL $(tail -1 "$WORK/$app.log")"; bad=1; continue; }
  fast=$(grep -E '^CHECK (PASS|FAIL)' "$WORK/$app.fast.txt" | tail -1); fast=${fast:-no CHECK line}
  lockv=" "; [ "$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1])).get("version",""))' "$d/.check.lock" 2>/dev/null)" = "$VER" ] && lockv=x
  pins=x; grep -hE 'uses:.*rhope-ops/archimedes_lever/\.github/workflows/' "$d"/.github/workflows/*.y*ml 2>/dev/null \
    | grep -vqE "@v${VER%.*}([\"' ]|$)" && pins=" "
  if [ "$DRY" = 1 ]; then echo "$app: dry run (local: $fast; would open a PR with auto-merge)"; continue; fi
  git -C "$d" -c push.negotiate=true push -q -u origin "$BR" > "$WORK/$app.push.txt" 2>&1 \
    || { echo "$app: FAIL push ($(tail -1 "$WORK/$app.push.txt"))"; bad=1; continue; }
  num=$(gh api "repos/$repo/pulls" -f title="Kit sync to $TAG" -f head="$BR" -f base=main \
        -f body="$(body "$fast" "$lockv" "$pins")" --jq .number 2>/dev/null) || { echo "$app: FAIL open PR"; bad=1; continue; }
  if gh api -X PUT "repos/$repo/pulls/$num/ccr/auto_merge" -f merge_method=merge > /dev/null 2>&1 \
     || gh pr merge "$num" -R "$repo" --auto --merge > /dev/null 2>&1; then
    echo "$app: PR #$num opened, auto-merge on (local: $fast)"
  else
    echo "$app: PR #$num opened; auto-merge could not be turned on: merge it when green"; bad=1
  fi
done
exit $bad
