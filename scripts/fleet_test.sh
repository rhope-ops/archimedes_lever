#!/usr/bin/env bash
# Kit fleet test: every active app is synced to the baseline kit and to the candidate kit, and each lane runs the
# full scripts/check.sh. The lanes run in parallel (FLEET_JOBS, default: half the CPUs), except the lanes of the
# apps in FLEET_SERIAL_APPS (default: schima kanon anax): they run after the others, one at a time.
# An app passes when the candidate fails no check that the baseline passes (a failure on both sides is not the kit's).
# The baseline sync leaves out a file that the candidate kit lists as moved and the app owns (scripts/fleet_base_sync.py).
# A candidate lane fails when its sync or kit install failed, it printed no CHECK line, or it failed a check (a FAIL line
# or a CHECK FAIL line) that the baseline did not fail.
# Usage: scripts/fleet_test.sh <baseline ref, e.g. v1.13.0> <candidate ref, e.g. HEAD> [new out dir]
#        scripts/fleet_test.sh --summary <out dir>   (only the summary, from the lane files of an earlier run)
# Writes <out>/summary.tsv and prints one line per app. Exit 0 when every app passes.
set -euo pipefail
KIT=$(cd "$(dirname "$0")/.." && pwd)
APPS=${FLEET_APPS:-"anax archon ion kanon schima"}   # active apps; nomos, poros, chrysos are frozen (26-12-08)
# Apps whose lanes may not run beside another lane: Schima's tests take a single-instance lock, and 2 lanes at once
# fail it (alone it passed 43 of 44; 2026-12-17). Set FLEET_SERIAL_APPS="" to run every lane in parallel.
# Kanon too: its WebBridge route test takes a single-instance lock ("Another copy of KanonRoutesTest is already running"
# when its base and candidate lanes ran at once; alone both passed, 2026-12-18). Anax too: its local WebBridge health
# call got an empty answer in one lane while the other ran (once on each side); alone both passed, 2026-12-18.
SERIAL=${FLEET_SERIAL_APPS-schima kanon anax}
# Every lane, at any kit ref, inherits the PowerShell 7 telemetry opt-out (a baseline before v2.1.0 does not set it).
export POWERSHELL_TELEMETRY_OPTOUT=1 POWERSHELL_UPDATECHECK=Off
SUMMARY_ONLY=0
if [ "${1:-}" = --summary ]; then
  [ $# -eq 2 ] && [ -d "$2" ] || { echo "usage: $0 --summary <out dir>" >&2; exit 2; }
  SUMMARY_ONLY=1; OUT=$(cd "$2" && pwd)
else
  [ $# -ge 2 ] || { echo "usage: $0 <baseline ref> <candidate ref> [new out dir]" >&2; exit 2; }
  OUT=${3:-$(mktemp -d)}
  # A new or empty folder only: the run deletes and re-creates its lane folders and kit worktrees inside it.
  if [ -e "$OUT" ] && [ -n "$(ls -A "$OUT")" ]; then echo "out dir $OUT is not empty; give a new folder" >&2; exit 2; fi
  mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
fi
n=$(nproc 2>/dev/null || echo 4); JOBS=${FLEET_JOBS:-$(( n > 1 ? n / 2 : 1 ))}   # half the CPUs: each lane runs its own parallel steps
OWNER=rhope-ops

if [ "$SUMMARY_ONLY" = 0 ]; then
cleanup() { for side in base cand; do git -C "$KIT" worktree remove --force "$OUT/kit-$side" 2>/dev/null || true; done; }
trap cleanup EXIT
for side in base cand; do                          # one kit worktree per side, at the exact commit
  ref=$1; [ "$side" = cand ] && ref=$2
  git -C "$KIT" worktree remove --force "$OUT/kit-$side" 2>/dev/null || true
  git -C "$KIT" worktree add -q --detach "$OUT/kit-$side" "$(git -C "$KIT" rev-parse "$ref^{commit}")"
done
echo "baseline $(git -C "$OUT/kit-base" rev-parse --short HEAD)  candidate $(git -C "$OUT/kit-cand" rev-parse --short HEAD)  jobs $JOBS  serial ${SERIAL:-none}"

lane() {   # $1 app, $2 side
  local app=$1 side=$2 d="$OUT/$1-$2" k="$OUT/kit-$2"
  rm -rf "$d"; git clone -q "https://github.com/$OWNER/$app" "$d" || { echo "CLONE FAIL" > "$d.check.txt"; return 0; }
  ( cd "$d"
    if [ "$side" = base ]; then
      # The baseline sync leaves out each file that the candidate kit lists as moved and that the app owns (not in its
      # kit lock): the old kit would stop on it (anax owns the UI standards since #407). The candidate's MOVED_FILES are
      # read in their own process; the wrapper (this kit's copy, so an older candidate works too) runs only the baseline kit's modules (plan 2026-12-17-fleet-test-moved-baseline.md).
      { python3 -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import sync_baseline as s; print("\n".join(s.MOVED_FILES))' \
          "$OUT/kit-cand/scripts" > "$d.moved.txt" \
        && python3 -I "$KIT/scripts/fleet_base_sync.py" --base-scripts "$k/scripts" --moved-file "$d.moved.txt" \
          -- --apply --baseline "$k"; } > "$d.sync.txt" 2>&1; echo "rc=$?" >> "$d.sync.txt"
    else
      python3 "$k/scripts/sync_baseline.py" --apply --baseline "$k" > "$d.sync.txt" 2>&1; echo "rc=$?" >> "$d.sync.txt"
    fi
    # The sync PR also moves the caller pins to the synced minor tag (@vX.Y): the candidate lane does the same, so it tests
    # the app as the sync PR leaves it (fleet test of v1.14.0, 2026-12-10). The baseline is the kit the app already pins.
    [ "$side" = cand ] && { python3 "$k/scripts/move_kit_pins.py" . >> "$d.sync.txt" 2>&1 || echo "rc=1" >> "$d.sync.txt"; }
    bash scripts/check.sh --kit-install > "$d.install.txt" 2>&1 < /dev/null; echo "rc=$?" >> "$d.install.txt"
    timeout 2400 bash scripts/check.sh < /dev/null > "$d.check.txt" 2>&1; echo "rc=$?" >> "$d.check.txt" ) || true
  echo "$(date -u +%H:%M) $app $side: $(grep -E '^CHECK (PASS|FAIL)' "$d.check.txt" | tail -1)"
}
export -f lane; export OUT OWNER KIT
par=; ser=
for app in $APPS; do case " $SERIAL " in *" $app "*) ser="$ser $app" ;; *) par="$par $app" ;; esac; done
jobs_of() { for app in "$@"; do printf '%s base\n%s cand\n' "$app" "$app"; done; }
# shellcheck disable=SC2086  # word splitting of the app lists is intended
{ jobs_of $par | xargs -r -P "$JOBS" -L 1 bash -c 'lane "$0" "$1"'
  jobs_of $ser | xargs -r -P 1 -L 1 bash -c 'lane "$0" "$1"'; }
fi

# Failed checks of one lane: each FAIL line, and a CHECK FAIL line (check.sh can stop with one and no FAIL line).
fails() { { grep -E '^FAIL  ' "$1" 2>/dev/null | sed 's/^FAIL  //'; grep -E '^CHECK FAIL' "$1" 2>/dev/null | grep -vE '^CHECK FAIL: [0-9]+ failed'; } | sort -u || true; }
rcof() { grep -E '^rc=' "$1" 2>/dev/null | tail -1 | cut -d= -f2 || true; }
printf 'app\tresult\tbaseline_fail\tcandidate_fail\tkit_caused\tapp_commit\n' > "$OUT/summary.tsv"
all=0
for app in $APPS; do
  b=$(fails "$OUT/$app-base.check.txt"); c=$(fails "$OUT/$app-cand.check.txt")
  new=$(comm -13 <(printf '%s\n' "$b") <(printf '%s\n' "$c") | sed '/^$/d')
  grep -qE '^CHECK (PASS|FAIL)' "$OUT/$app-cand.check.txt" 2>/dev/null || new="no CHECK line (clone, timeout or crash)"
  [ "$(rcof "$OUT/$app-cand.sync.txt")" = 0 ] || new="${new:+$new; }candidate sync failed"
  [ "$(rcof "$OUT/$app-cand.install.txt")" = 0 ] || new="${new:+$new; }candidate kit install failed"
  # A baseline that did not sync or install runs on the app's own kit: its failures prove nothing, so it excuses none.
  for f in sync install; do [ "$(rcof "$OUT/$app-base.$f.txt")" = 0 ] || new="${new:+$new; }baseline $f failed (no valid baseline)"; done
  grep -qE '^CHECK (PASS|FAIL)' "$OUT/$app-base.check.txt" 2>/dev/null || new="${new:+$new; }baseline gave no CHECK line"
  res=pass; [ -n "$new" ] && { res=fail; all=1; }
  sha=$(git -C "$OUT/$app-cand" rev-parse --short HEAD 2>/dev/null || echo -)
  j() { printf '%s' "$1" | paste -sd ';' -; }
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$app" "$res" "$(j "$b")" "$(j "$c")" "$(j "$new")" "$sha" >> "$OUT/summary.tsv"
  echo "$app: $res${new:+ (kit-caused: $(j "$new"))}"
done
echo "summary: $OUT/summary.tsv"
exit $all
