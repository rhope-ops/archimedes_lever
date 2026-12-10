#!/usr/bin/env bash
# Kit fleet test: every active app is synced to the baseline kit and to the candidate kit, and each lane runs the
# full scripts/check.sh. The lanes run in parallel (FLEET_JOBS, default: the number of CPUs).
# An app passes when the candidate fails no check that the baseline passes (a failure on both sides is not the kit's).
# Usage: scripts/fleet_test.sh <baseline ref, e.g. v1.13.0> <candidate ref, e.g. HEAD> [out dir]
# Writes <out>/summary.tsv and prints one line per app. Exit 0 when every app passes.
set -euo pipefail
[ $# -ge 2 ] || { echo "usage: $0 <baseline ref> <candidate ref> [out dir]" >&2; exit 2; }
KIT=$(cd "$(dirname "$0")/.." && pwd)
OUT=${3:-$(mktemp -d)}; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
JOBS=${FLEET_JOBS:-$(nproc 2>/dev/null || echo 4)}
APPS=${FLEET_APPS:-"anax archon ion kanon schima"}   # active apps; nomos, poros, chrysos are frozen (26-12-08)
OWNER=rhope-ops

for side in base cand; do                          # one kit worktree per side, at the exact commit
  ref=$1; [ "$side" = cand ] && ref=$2
  rm -rf "$OUT/kit-$side"; git -C "$KIT" worktree remove --force "$OUT/kit-$side" 2>/dev/null || true
  git -C "$KIT" worktree add -q --detach "$OUT/kit-$side" "$(git -C "$KIT" rev-parse "$ref^{commit}")"
done
echo "baseline $(git -C "$OUT/kit-base" rev-parse --short HEAD)  candidate $(git -C "$OUT/kit-cand" rev-parse --short HEAD)  jobs $JOBS"

lane() {   # $1 app, $2 side
  local app=$1 side=$2 d="$OUT/$1-$2" k="$OUT/kit-$2"
  rm -rf "$d"; git clone -q "https://github.com/$OWNER/$app" "$d" || { echo "CLONE FAIL" > "$d.check.txt"; return 0; }
  ( cd "$d"
    python3 "$k/scripts/sync_baseline.py" --apply --baseline "$k" > "$d.sync.txt" 2>&1 || echo "SYNC rc=$?" >> "$d.sync.txt"
    bash scripts/check.sh --kit-install > "$d.install.txt" 2>&1 < /dev/null || true
    timeout 2400 bash scripts/check.sh < /dev/null > "$d.check.txt" 2>&1; echo "rc=$?" >> "$d.check.txt" ) || true
  echo "$(date -u +%H:%M) $app $side: $(grep -E '^CHECK (PASS|FAIL)' "$d.check.txt" | tail -1)"
}
export -f lane; export OUT OWNER
for app in $APPS; do printf '%s base\n%s cand\n' "$app" "$app"; done | xargs -P "$JOBS" -L 1 bash -c 'lane "$0" "$1"'

fails() { grep -E '^FAIL  ' "$1" 2>/dev/null | sed 's/^FAIL  //' | sort -u; }
printf 'app\tresult\tbaseline_fail\tcandidate_fail\tkit_caused\tapp_commit\n' > "$OUT/summary.tsv"
all=0
for app in $APPS; do
  b=$(fails "$OUT/$app-base.check.txt"); c=$(fails "$OUT/$app-cand.check.txt")
  new=$(comm -13 <(printf '%s\n' "$b") <(printf '%s\n' "$c") | sed '/^$/d')
  grep -qE '^CHECK (PASS|FAIL)' "$OUT/$app-cand.check.txt" 2>/dev/null || new="no CHECK line (clone, timeout or crash)"
  res=pass; [ -n "$new" ] && { res=fail; all=1; }
  sha=$(git -C "$OUT/$app-cand" rev-parse --short HEAD 2>/dev/null || echo -)
  j() { printf '%s' "$1" | paste -sd ';' -; }
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$app" "$res" "$(j "$b")" "$(j "$c")" "$(j "$new")" "$sha" >> "$OUT/summary.tsv"
  echo "$app: $res${new:+ (kit-caused: $(j "$new"))}"
done
echo "summary: $OUT/summary.tsv"
for side in base cand; do git -C "$KIT" worktree remove --force "$OUT/kit-$side" 2>/dev/null || true; done
exit $all
