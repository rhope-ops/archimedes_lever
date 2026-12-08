#!/usr/bin/env bash
# Session check-in for every clone: the SessionStart hook runs it at session start.
# Prevents: a session that works on several repos (project folder = a parent of the clones) starts with no push check in
#   the clones, because scripts/session_checkin.sh ran only in the project folder; and a session with no name denylist
#   pushes with the name check off (the Administrator, 26-12-08: option A).
# Usage: bash scripts/checkin_clones.sh [ROOT]   (ROOT: the project folder; default $CLAUDE_PROJECT_DIR, else the current folder)
#        bash scripts/checkin_clones.sh --test   (self-test: temporary folders, no network)
# Network: none itself; each clone's scripts/session_checkin.sh does one fetch of its origin.
# Writes: none itself; each clone's session_checkin.sh sets that clone's git config (core.hooksPath, merge driver).
# Credentials: none.
set -uo pipefail

# deny_state SCRIPTS_DIR: "yes" when the content check of that clone finds a name denylist, "no" when it finds none,
# "unknown" when the clone has no check_content_scan.py. Prints only the word, never the names.
deny_state() {
  [ -f "$1/check_content_scan.py" ] || { echo unknown; return; }
  python3 -c 'import sys
sys.path.insert(0, sys.argv[1])
import check_content_scan as s
print("yes" if s.load_denylist() else "no")' "$1" 2>/dev/null || echo unknown
}

# checkin ROOT: run session_checkin.sh in ROOT and in each git clone one level under it. Prints a few lines per clone.
# Returns 1 when a clone has no push check or no name denylist (the session must fix it before a push), else 0.
checkin() {
  local root="$1" d n hooks deny bad=0 seen_deny=""
  for d in "$root" "$root"/*/; do
    d="${d%/}"
    [ -e "$d/.git" ] || continue
    n=$(basename "$d")
    if [ -f "$d/scripts/session_checkin.sh" ]; then
      (cd "$d" && bash scripts/session_checkin.sh 2>&1 | sed "s|^|[$n] |")  # every line: notices, TITLE, alarms
    else
      echo "[$n] CHECK-IN FAIL: no scripts/session_checkin.sh (cached mode?): run scripts/check.sh --kit-install, then bash scripts/session_checkin.sh in $d"
      bad=1
    fi
    hooks=$(git -C "$d" config --get core.hooksPath || true)
    case "$hooks" in /*|'') ;; *) hooks="$d/$hooks" ;; esac  # git reads a relative hooks path from the clone
    if [ -z "$hooks" ] || [ ! -d "$hooks" ]; then
      echo "[$n] PUSH CHECK FAIL: core.hooksPath is not set, so a push from this clone runs no content check; run bash scripts/session_checkin.sh in $d"
      bad=1
    fi
    deny=$(deny_state "$d/scripts")
    [ "$deny" = unknown ] || seen_deny="$deny"
  done
  if [ -z "$seen_deny" ]; then
    echo "NAME CHECK WARN: no clone could run its name denylist lookup (scripts/check_content_scan.py), so this check-in cannot tell whether names are checked"
  elif [ "$seen_deny" = no ]; then
    echo "NAME CHECK FAIL: no name denylist in this session (PII_GUARD_DENYLIST, PII_GUARD_DENYLIST_FILE or" \
      "\$HOME/.config/pii-guard/denylist.txt). Every push in the DoD tier fails until you add it (docs/FIRST_USE.md)."
    bad=1
  fi
  return "$bad"
}

if [ "${1:-}" = "--test" ]; then
  tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
  fail=0
  ok() {  # ok NAME RC: print the case result; any non-zero RC fails the self-test
    if [ "$2" = 0 ]; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi
  }
  mkdir -p "$tmp/root/a/scripts" "$tmp/root/b" "$tmp/root/notrepo"
  git -C "$tmp/root/a" init -q && git -C "$tmp/root/b" init -q
  # shellcheck disable=SC2016  # the $PWD must expand in the written script, not here
  printf '#!/usr/bin/env bash\nmkdir -p scripts/git-hooks; git config core.hooksPath "$PWD/scripts/git-hooks"; echo "hooks: set (installed now)"\n' > "$tmp/root/a/scripts/session_checkin.sh"
  printf 'def load_denylist():\n    import os\n    return [x for x in os.environ.get("T_DENY", "").split(",") if x]\n' > "$tmp/root/a/scripts/check_content_scan.py"
  out=$(T_DENY=x checkin "$tmp/root"); rc=$?
  ok "runs the check-in in a clone under the root" "$(grep -q '^\[a\] hooks: set' <<<"$out"; echo $?)"
  ok "a clone without the script fails loudly" "$(grep -q '^\[b\] CHECK-IN FAIL' <<<"$out"; echo $?)"
  ok "a clone without a hooks path fails loudly" "$(grep -q '^\[b\] PUSH CHECK FAIL' <<<"$out"; echo $?)"
  ok "a folder that is not a clone is skipped" "$(grep -q 'notrepo' <<<"$out"; [ $? = 1 ]; echo $?)"
  ok "returns 1 when a clone has no push check" "$([ "$rc" = 1 ]; echo $?)"
  rm -rf "$tmp/root/b"
  out=$(T_DENY=x checkin "$tmp/root"); rc=$?
  ok "returns 0 when every clone has its push check and a denylist exists" "$([ "$rc" = 0 ]; echo $?)"
  out=$(T_DENY='' checkin "$tmp/root"); rc=$?
  ok "no denylist: NAME CHECK FAIL and return 1" "$(grep -q '^NAME CHECK FAIL' <<<"$out" && [ "$rc" = 1 ]; echo $?)"
  # A clone with a hooks path but no check-in script must still fail (the FAIL line alone is not enough).
  mkdir -p "$tmp/root2/c/scripts/git-hooks"; git -C "$tmp/root2/c" init -q
  git -C "$tmp/root2/c" config core.hooksPath "$tmp/root2/c/scripts/git-hooks"
  out=$(T_DENY=x checkin "$tmp/root2"); rc=$?
  ok "no check-in script but a hooks path: CHECK-IN FAIL and return 1" "$(grep -q '^\[c\] CHECK-IN FAIL' <<<"$out" && [ "$rc" = 1 ]; echo $?)"
  [ "$fail" = 0 ] && echo "CHECKIN CLONES TEST PASS" || echo "CHECKIN CLONES TEST FAIL"
  exit "$fail"
fi

checkin "${1:-${CLAUDE_PROJECT_DIR:-$PWD}}"
exit 0  # a SessionStart hook only informs; the FAIL lines tell the session what to fix before a push
