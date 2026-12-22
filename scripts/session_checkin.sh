#!/usr/bin/env bash
# Session check-in: run at the start and the end of each session.
# Prevents: a session starts with the git hooks path unset, a stale origin/main, or an unseen kit, denylist or audit notice, so a guard is off
# Self-test of the hooks-path setup (temporary repos, no network): bash scripts/session_checkin.sh --test
# Network: the git remote "origin" (one fetch of origin/main); with the token log hook installed, one ls-remote of
# its private log repo; with scripts/anax.lock.json, one ls-remote of the Anax engine tags (github.com/rhope-ops/anax);
# none in the self-test.
# Writes: the git config keys core.hooksPath (the kit's hooks folder) and merge.rows.driver of this clone; the self-test: temporary repos.
# Credentials: none itself; the fetch and the Anax tag read use the credentials git already has for github.com.
set -uo pipefail
t0=$(date +%s%N 2>/dev/null)  # nanoseconds where date has %N (GNU); the run's time is compared with its baseline below

# Git hooks for every agent (scripts/git-hooks/pre-push blocks force-pushes). Set when no hooks path is set, when it is the
# old relative value, or when it names a scripts/git-hooks folder that is gone (a moved clone). The path is absolute, in
# the main clone (not a linked worktree that can be removed): git looks for a relative path in the folder a command runs
# in, so "git --git-dir=<repo>/.git push" from another folder would find no hook. Another hooks path is kept.
# core.hooksPath hides .git/hooks; our pre-push chains to an old .git/hooks/pre-push (Git LFS). Other old hooks: warned below.
want_hooks() {  # the absolute scripts/git-hooks of the main clone (of this worktree when the main clone has none)
  local common want
  common=$(cd "$(git rev-parse --git-common-dir)" && pwd -P)
  want="$(dirname "$common")/scripts/git-hooks"
  [ "$(basename "$common")" = .git ] && [ -d "$want" ] || want="$(git rev-parse --show-toplevel)/scripts/git-hooks"
  printf '%s' "$want"
}
# sets core.hooksPath where the rule above says; prints the path, and " (installed now)" when it set one
fix_hooks() {
  local hooks want fix=0
  hooks=$(git config --get core.hooksPath || true)
  want=$(want_hooks)
  case "$hooks" in
    ''|scripts/git-hooks) fix=1 ;;
    */scripts/git-hooks) [ -d "$hooks" ] || fix=1 ;;
  esac
  if [ "$fix" = 1 ] && [ -d "$want" ] && git config core.hooksPath "$want"; then
    printf '%s (installed now)' "$want"
  else
    printf '%s' "${hooks:-none}"
  fi
}

# merge_driver_line: set the git merge driver "rows" (scripts/merge_rows.py, used by .gitattributes for docs/DECISIONS.md) when
# the script exists; the same value each time, so a repeat run changes nothing. Prints one line, or nothing without the script.
merge_driver_line() {
  [ -f scripts/merge_rows.py ] || return 0
  git config merge.rows.driver 'python3 scripts/merge_rows.py %O %A %B' && echo "merge:       rows driver set (docs/DECISIONS.md merges by row)"
}

# token_log_line HOOKS_DIR: the TOKEN LOG lines of the installed token log hook (scripts/token_log.py) in HOOKS_DIR:
# the private log repo ("token_log_repo" of its kit.config.json, or TOKEN_LOG_REPO) when this session cannot reach it,
# so the agent attaches it and the log stays private, and the newest ALARM line of its push.log (TOKEN_LOG_HOME).
# One more line when the installed hook's "token_log_repo" names another owner/name than this repo's kit.config.json
# (read from the current folder; no line when this repo has no such file or key): the installed copy is old.
# Nothing when no hook is installed or TOKEN_LOG=off.
token_log_line() {
  local d="$1" url name alarm drift info
  [ -f "$d/token_log.py" ] && [ "${TOKEN_LOG:-}" != off ] || return 0
  info=$(python3 -c 'import json, sys
def cfg(p):
    try:
        return (json.load(open(p)).get("token_log_repo") or "").strip()
    except (OSError, ValueError, AttributeError):
        return ""
def norm(v):
    v = v.rstrip("/")
    return "/".join(v[:-4].split("/")[-2:] if v.endswith(".git") else v.split("/")[-2:])
u, k = cfg(sys.argv[1]), cfg("kit.config.json")
a, b = norm(u), norm(k)
print(u)
if a and b and a != b:
    print("TOKEN LOG DRIFT: installed %s, kit %s; publish a kit release tag so new sessions install the new target." % (a, b))' \
    "$d/kit.config.json" 2>/dev/null)
  info="${info//$'\r'/}"  # Python on Windows ends a line with CR LF
  url=${TOKEN_LOG_REPO:-$(printf '%s\n' "$info" | head -n 1)}
  drift=$(printf '%s\n' "$info" | tail -n +2)
  [ -n "$drift" ] && echo "$drift"
  case "$url" in -*) url="" ;; esac
  local tmo=""; command -v timeout >/dev/null && tmo="timeout 30"  # macOS has no timeout
  if [ -n "$url" ] && ! GIT_TERMINAL_PROMPT=0 $tmo git ls-remote --heads "$url" >/dev/null 2>&1; then
    name=${url%/}; name=${name%.git}; name=${name#https://github.com/}
    echo "TOKEN LOG:   the private log repo $name is not reachable: the rows go to origin without costs/ and limits/." \
      "Do not attach it yourself (add_repo); tell the Administrator to add $name under Repositories in the cloud environment settings"
  fi
  alarm=$(grep ' ALARM: the session log' "${TOKEN_LOG_HOME:-$HOME/.claude/token-log}/push.log" 2>/dev/null | tail -n 1)
  [ -n "$alarm" ] && echo "TOKEN LOG:   $alarm"
  return 0
}

# lock_age_line ROOT: in a repo with scripts/anax.lock.json, how many engine-v* tags of Anax are newer than the locked one
# (the Administrator, 2026-12-17: "add the lock-age check"). One ls-remote of the Anax tags at the fixed address below
# (Anax is private: git uses the github.com sign-in it already has, as for the origin fetch; no new token). URL is a second
# argument for the self-test only (a local folder); the main run passes none. Offline, no sign-in, or a lock with no
# engine-vNN tag: "lock age: unknown"; never a failure.
lock_age_line() {
  local lock="$1/scripts/anax.lock.json" url="${2:-https://github.com/rhope-ops/anax.git}" have newest n m tmo=""
  [ -f "$lock" ] || return 0
  have=$(python3 -I -c 'import json, re, sys
try:
    t = json.load(open(sys.argv[1], encoding="utf-8")).get("tag", "")
except (OSError, ValueError, AttributeError):
    t = ""
print(t if re.fullmatch(r"engine-v[1-9][0-9]*", str(t)) else "")' "$lock" 2>/dev/null)
  have="${have%$'\r'}"
  if [ -z "$have" ]; then echo "lock age: unknown (scripts/anax.lock.json names no engine-vNN tag)"; return 0; fi
  command -v timeout >/dev/null && tmo="timeout 30"  # macOS has no timeout
  newest=$(GIT_TERMINAL_PROMPT=0 $tmo git ls-remote --tags --refs "$url" 'engine-v*' 2>/dev/null \
    | sed -n 's#.*refs/tags/engine-v\([1-9][0-9]*\)$#\1#p' | sort -n | tail -n 1)
  if [ -z "$newest" ]; then echo "lock age: unknown ($have; the Anax tags cannot be read)"; return 0; fi
  n=$((10#${have#engine-v})); m=$((10#$newest))
  echo "lock age: $have, newest engine-v$m, behind $((m > n ? m - n : 0))"
  [ "$m" -gt "$n" ] && echo "WARN  lock age: scripts/anax.lock.json is $((m - n)) engine tag(s) behind engine-v$m; take the new engine in a lock update PR"
  return 0
}

# ag_vm_wait: in an Antigravity VM (/opt/antigravity), wait up to 90 s for startup env-setup.sh to write env-setup.exit
# before starting the checkin timer, without launching a second concurrent env-setup.sh.
ag_vm_wait() {
  [ -d "${AG_VM_MARKER:-/opt/antigravity}" ] || return 0
  local i=0
  if [ -f "$HOME/env-setup.sh" ] && [ ! -f "$HOME/env-setup.exit" ]; then
    while [ ! -f "$HOME/env-setup.exit" ] && [ "$i" -lt 90 ]; do sleep 1; i=$((i + 1)); done
  fi
}

# psa_ready PWSH: true when the PSScriptAnalyzer module is in a PowerShell module folder: $PSModulePath, the user folder,
# the all-users folder (AG_PS_MODULES_ALL; default /usr/local/share/powershell/Modules) and the folder of pwsh itself.
# A look at the folders, not a pwsh start (that takes seconds).
psa_ready() {
  local d dirs=()
  IFS=: read -ra dirs <<<"${PSModulePath:-}"
  dirs+=("$HOME/.local/share/powershell/Modules" "${AG_PS_MODULES_ALL:-/usr/local/share/powershell/Modules}"
         "$(dirname "$(readlink -f "$1" 2>/dev/null || printf '%s' "$1")")/Modules")
  for d in "${dirs[@]}"; do
    [ -n "$d" ] || continue
    [ -f "$d/PSScriptAnalyzer/PSScriptAnalyzer.psd1" ] && return 0
    compgen -G "$d/PSScriptAnalyzer/*/PSScriptAnalyzer.psd1" >/dev/null && return 0
  done
  return 1
}

# ag_vm_line: in an Antigravity VM (/opt/antigravity), check each preinstalled check tool truthfully and print status.
ag_vm_line() {
  [ -d "${AG_VM_MARKER:-/opt/antigravity}" ] || return 0
  local check_path="$HOME/go/bin:$HOME/.local/bin:$PATH" missing=() tool pw
  for tool in pwsh ruff shellcheck bandit gitleaks; do
    PATH="$check_path" command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
  done
  if ! pw=$(PATH="$check_path" command -v pwsh 2>/dev/null) || ! psa_ready "$pw"; then missing+=("PSScriptAnalyzer"); fi
  if [ "${#missing[@]}" -eq 0 ]; then
    echo "ag-tools:    pwsh, PSScriptAnalyzer, ruff, shellcheck, bandit, gitleaks ready (do not ask to install check tools)"
  else
    echo "ag-tools:    missing: ${missing[*]} (run bash ~/env-setup.sh; do not ask the Administrator to install check tools)"
  fi
}

if [ "${1:-}" = "--test" ]; then
  export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1  # the host's git config must not change the cases
  # shellcheck disable=SC2046  # one name for each word
  unset $(git rev-parse --local-env-vars)  # a Git hook sets GIT_DIR: with it the sample repos below would be the real one
  # A failed mktemp must stop here: "cd ''" succeeds, and the trap below would then delete the current folder.
  t=$(mktemp -d) && [ -n "$t" ] || { echo "CHECKIN TEST FAIL: no temporary folder"; exit 1; }
  t=$(cd "$t" && pwd -P) && [ -n "$t" ] || { echo "CHECKIN TEST FAIL: no temporary folder"; exit 1; }
  trap 'rm -rf "$t"' EXIT
  fails=0
  # eq NAME GOT WANT: print ok or FAIL, and remember a failure
  eq() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1 (got '$2', want '$3')"; fails=1; fi; }
  # peq NAME GOT WANT: like eq for a folder path. Git for Windows stores C:/dir where bash says /c/dir, so both go to the bash form.
  peq() { if command -v cygpath >/dev/null 2>&1; then eq "$1" "$(cygpath -u "$2")" "$(cygpath -u "$3")"; else eq "$1" "$2" "$3"; fi; }
  # hp REPO: the core.hooksPath set in that repo
  hp() { git -C "$1" config --get core.hooksPath; }
  git init -q -b main "$t/r"; mkdir -p "$t/r/scripts/git-hooks"; echo '#!/bin/sh' > "$t/r/scripts/git-hooks/pre-push"
  git -C "$t/r" add -A; git -C "$t/r" -c user.email=t@t -c user.name=t -c commit.gpgsign=false commit -q -m a
  eq "no hooks path: set to the absolute path" "$(cd "$t/r" && fix_hooks)" "$t/r/scripts/git-hooks (installed now)"
  peq "  stored" "$(hp "$t/r")" "$t/r/scripts/git-hooks"
  peq "already right: kept, not set again" "$(cd "$t/r" && fix_hooks)" "$t/r/scripts/git-hooks"
  git -C "$t/r" config core.hooksPath scripts/git-hooks
  peq "the old relative value: made absolute" "$(cd "$t/r" && fix_hooks >/dev/null; hp "$t/r")" "$t/r/scripts/git-hooks"
  git -C "$t/r" config core.hooksPath "$t/gone/scripts/git-hooks"
  peq "a moved clone (the path is gone): repaired" "$(cd "$t/r/scripts" && fix_hooks >/dev/null; hp "$t/r")" "$t/r/scripts/git-hooks"
  git -C "$t/r" config core.hooksPath .husky
  eq "another hooks path: kept" "$(cd "$t/r" && fix_hooks; echo " $(hp "$t/r")")" ".husky .husky"
  mkdir -p "$t/other/scripts/git-hooks"; git -C "$t/r" config core.hooksPath "$t/other/scripts/git-hooks"
  peq "another existing scripts/git-hooks: kept" "$(cd "$t/r" && fix_hooks >/dev/null; hp "$t/r")" "$t/other/scripts/git-hooks"
  git -C "$t/r" config --unset core.hooksPath
  git -C "$t/r" worktree add -q -b wtb "$t/wt"
  peq "a linked worktree: the main clone's path" "$(cd "$t/wt" && fix_hooks >/dev/null; hp "$t/r")" "$t/r/scripts/git-hooks"
  git init -q -b main "$t/bare-of-hooks"
  eq "no scripts/git-hooks folder: nothing set" "$(cd "$t/bare-of-hooks" && fix_hooks; echo " $(hp "$t/bare-of-hooks")")" "none "
  # Live checkin (TITLE and KIT lines via inline Python): reuse one temporary repo $t/k
  self_script="$(cd "$(dirname "$0")" && pwd -P)/$(basename "$0")"
  mkdir -p "$t/k/scripts"
  git init -q -b main "$t/k"
  printf '# Demo: agent instructions\n\n- Time zone: UTC\n- Short name: Demo\n' > "$t/k/AGENTS.md"
  git -C "$t/k" add -A; git -C "$t/k" -c user.email=t@t -c user.name=t -c commit.gpgsign=false commit -q -m init
  printf 'TIME  2026-01-01 pass\n' > "$t/k/.git/check-last"
  # run_live: run this script inside $t/k without network token-log or AG VM checks
  run_live() { (cd "$t/k" && TOKEN_LOG=off AG_VM_MARKER="$t/no-ag" bash "$self_script" 2>&1); }
  # Session names: the TITLE line takes the short name, else the project name's first word, else "Kit"
  today=$(TZ=UTC date +%F)
  printf '# Anax: agent instructions\n\n- Time zone: UTC\n- Short name: Anax\n' > "$t/k/AGENTS.md"
  eq "TITLE: the short name" "$(run_live | grep '^TITLE:')" \
    "TITLE:       Anax · <task, 2-6 words> · $today (tag project:anax); keep a title that already has this form; steps: .claude/skills/handoff/SKILL.md \"Session names\""
  printf '# ICF Companion: agent instructions\n\n- Time zone: UTC\n- Short name: {{SHORT_NAME}}\n' > "$t/k/AGENTS.md"
  eq "TITLE: a placeholder falls back to the name" "$(run_live | grep -c '^TITLE:       ICF · ')" "1"
  printf '# R: agent instructions\r\n\r\n- Time zone: UTC\r\n- Short name: Anax  \r\n' > "$t/k/AGENTS.md"
  eq "TITLE: CRLF and end spaces trimmed" "$(run_live | grep -c '(tag project:anax);')" "1"
  printf '# {{PROJECT_NAME}}: agent instructions\n\n- Time zone: {{TIMEZONE}}\n- Short name: {{SHORT_NAME}}\n' > "$t/k/AGENTS.md"
  eq "TITLE: the kit clone is Kit" "$(run_live | grep '^SESSIONS:' | grep -o 'project:kit')" "project:kit"
  # The KIT line: a lock-listed kit script missing on disk is named; all present, or no lock: no line
  printf '{"commit": "x", "files": {"scripts/a.py": "1", "scripts/b.py": "2", "AGENTS.md": "3"}}' > "$t/k/.check.lock"
  touch "$t/k/scripts/a.py"
  eq "KIT: vendored missing script names tracked scripts" "$(run_live | grep -c '^KIT:         1 tracked kit scripts that .check.lock lists are missing')" "1"
  printf '{"commit": "x", "mode": "cached", "files": {"scripts/a.py": "1", "scripts/b.py": "2", "AGENTS.md": "3"}}' > "$t/k/.check.lock"
  eq "KIT: cached missing script names package mode" "$(run_live | grep -c '^KIT:         1 kit scripts that .check.lock lists are missing (a fresh clone in package mode)')" "1"
  touch "$t/k/scripts/b.py"
  eq "KIT: all kit scripts present: no line" "$(run_live | grep '^KIT:' || true)" ""
  printf '[]\n' > "$t/k/.check.lock"
  live_out=$(run_live)
  eq "KIT: non-dict .check.lock reports unreadable" "$(printf '%s\n' "$live_out" | grep '^KIT:')" "KIT:         .check.lock cannot be read"
  eq "live checkin: non-dict .check.lock prints unreadable without traceback" "$(printf '%s\n' "$live_out" | grep -c '^KIT:         \.check\.lock cannot be read$')" "1"
  eq "live checkin: non-dict .check.lock preserves subsequent lines" "$(printf '%s\n' "$live_out" | grep -c '^check:       2026-01-01 pass$')" "1"
  eq "live checkin: non-dict .check.lock has no AttributeError" "$(printf '%s\n' "$live_out" | grep -c 'AttributeError')" "0"
  rm "$t/k/.check.lock"; eq "KIT: no lock: no line" "$(run_live | grep '^KIT:' || true)" ""
  # TOKEN LOG: an installed hook whose private log repo cannot be reached, then can; an ALARM line in push.log
  unset TOKEN_LOG TOKEN_LOG_REPO  # the host's settings must not change the cases
  cd "$t" || exit 1  # a folder with no kit.config.json: the drift line reads the current folder
  mkdir -p "$t/h"; touch "$t/h/token_log.py"; printf '{"token_log_repo": "file://%s/none.git"}' "$t" > "$t/h/kit.config.json"
  eq "TOKEN LOG: not reachable: no self-attach" "$(TOKEN_LOG_HOME="$t/h" token_log_line "$t/h" | grep -c 'Do not attach it yourself (add_repo); tell the Administrator to add file://')" "1"
  git init -q --bare "$t/none.git"
  eq "TOKEN LOG: reachable, no alarm: no line" "$(TOKEN_LOG_HOME="$t/h" token_log_line "$t/h")" ""
  printf '%s\n' "x remote: ALARM attach evil/repo" "2026-01-01T00:00:00+00:00 s ALARM: the session log has replies" > "$t/h/push.log"
  eq "TOKEN LOG: the newest ALARM line of the hook (not a line that only names ALARM)" \
    "$(TOKEN_LOG_HOME="$t/h" token_log_line "$t/h")" "TOKEN LOG:   2026-01-01T00:00:00+00:00 s ALARM: the session log has replies"
  echo "x remote: ALARM attach evil/repo" > "$t/h/push.log"
  eq "TOKEN LOG: a push error that names ALARM: no line" "$(TOKEN_LOG_HOME="$t/h" token_log_line "$t/h")" ""
  eq "TOKEN LOG: no hook installed: no line" "$(token_log_line "$t/none")" ""
  # lock age: a local tags repo stands in for Anax (no network)
  git init -q -b main "$t/anax"; git -C "$t/anax" -c user.email=t@t -c user.name=t -c commit.gpgsign=false commit -q --allow-empty -m a
  for v in 9 10 87 88 099; do git -C "$t/anax" -c tag.gpgsign=false tag "engine-v$v"; done  # engine-v099: not a version
  git -C "$t/anax" -c tag.gpgsign=false tag other-v99
  mkdir -p "$t/la/scripts"
  eq "lock age: no lock: no line" "$(lock_age_line "$t/none" "$t/anax")" ""
  printf '{"tag": "engine-v87"}' > "$t/la/scripts/anax.lock.json"
  eq "lock age: behind 1 (numeric order, other tags ignored)" "$(lock_age_line "$t/la" "$t/anax" | head -n 1)" \
    "lock age: engine-v87, newest engine-v88, behind 1"
  eq "lock age: behind 1 gives a WARN line" "$(lock_age_line "$t/la" "$t/anax" | grep -c '^WARN  lock age: ')" "1"
  printf '{"tag": "engine-v88"}' > "$t/la/scripts/anax.lock.json"
  eq "lock age: current: behind 0, no WARN" "$(lock_age_line "$t/la" "$t/anax")" "lock age: engine-v88, newest engine-v88, behind 0"
  eq "lock age: offline: unknown, no failure" "$(lock_age_line "$t/la" "$t/no-such-repo"; echo "rc=$?")" \
    "lock age: unknown (engine-v88; the Anax tags cannot be read)
rc=0"
  printf '{"tag": "main"}' > "$t/la/scripts/anax.lock.json"
  eq "lock age: no engine-vNN tag: unknown" "$(lock_age_line "$t/la" "$t/anax")" "lock age: unknown (scripts/anax.lock.json names no engine-vNN tag)"
  printf '{"tag": "engine-v08"}' > "$t/la/scripts/anax.lock.json"
  eq "lock age: a leading zero is not an engine-vNN tag" "$(lock_age_line "$t/la" "$t/anax")" "lock age: unknown (scripts/anax.lock.json names no engine-vNN tag)"
  printf '[]' > "$t/la/scripts/anax.lock.json"
  eq "lock age: a lock that is not an object: unknown" "$(lock_age_line "$t/la" "$t/anax")" "lock age: unknown (scripts/anax.lock.json names no engine-vNN tag)"
  # TOKEN LOG DRIFT: the installed hook's repo against this repo's kit.config.json (compared by owner/name)
  mkdir -p "$t/d/hook" "$t/d/kit"; touch "$t/d/hook/token_log.py"
  printf '{"token_log_repo": "https://github.com/acme/old-logs"}' > "$t/d/hook/kit.config.json"
  printf '{"token_log_repo": "https://github.com/acme/logs"}' > "$t/d/kit/kit.config.json"
  eq "TOKEN LOG DRIFT: other owner/name: one line" "$(cd "$t/d/kit" && token_log_line "$t/d/hook" | grep -c '^TOKEN LOG DRIFT: installed acme/old-logs, kit acme/logs; publish a kit release tag')" "1"
  printf '{"token_log_repo": "https://github.com/acme/logs.git/"}' > "$t/d/hook/kit.config.json"
  eq "TOKEN LOG DRIFT: same owner/name (.git and end slash ignored): no line" "$(cd "$t/d/kit" && token_log_line "$t/d/hook" | grep -c DRIFT)" "0"
  printf '{"kit_repo": "acme/kit"}' > "$t/d/kit/kit.config.json"
  eq "TOKEN LOG DRIFT: the kit file has no key: no line" "$(cd "$t/d/kit" && token_log_line "$t/d/hook" | grep -c DRIFT)" "0"
  rm "$t/d/kit/kit.config.json"
  eq "TOKEN LOG DRIFT: no kit.config.json: no line" "$(cd "$t/d/kit" && token_log_line "$t/d/hook" | grep -c DRIFT)" "0"
  mkdir -p "$t/ag" "$t/empty-bin"
  eq "AG VM: absent marker prints nothing" "$(AG_VM_MARKER="$t/no-ag" ag_vm_line)" ""
  eq "AG VM: missing tools reported truthfully" "$(HOME="$t/ag" PATH="/bin:/usr/bin" AG_VM_MARKER="$t/ag" ag_vm_line | grep -c 'missing:')" "1"
  [ "$fails" = 0 ] && echo "CHECKIN TEST PASS" || { echo "CHECKIN TEST FAIL"; exit 1; }
  exit 0
fi

ag_vm_wait
t0=$(date +%s%N 2>/dev/null)  # reset after cold-boot wait so VM setup time does not inflate checkin baseline
top=$(git rev-parse --show-toplevel) && cd "$top" || exit 1  # paths below are repo-relative; a run from a subfolder must still find them
git_dir=$(git rev-parse --git-dir)
py_tmp="$git_dir/checkin-py.$$"
trap 'rm -f "$py_tmp" "$git_dir/checkin-token.$$" "$git_dir/checkin-lock.$$"' EXIT

# Overlap git fetch, consolidated Python checks, and bash hooks/status checks.
git fetch --quiet origin main >/dev/null 2>&1 &
fetch_pid=$!
token_out="$git_dir/checkin-token.$$"
token_log_line "$HOME/.claude/hooks" >"$token_out" 2>&1 &
token_pid=$!
lock_out="$git_dir/checkin-lock.$$"
lock_age_line "$top" >"$lock_out" 2>&1 &
lock_pid=$!

origin=$(git remote get-url origin 2>/dev/null || true); origin=${origin%/}; origin=${origin%.git}; origin=${origin##*/}
is_kit=0; [ "${origin,,}" = "archimedes_lever" ] && is_kit=1
python3 - "$top" "$git_dir" "$is_kit" "$t0" >"$py_tmp" <<'PYEOF' &
import argparse, contextlib, datetime, io, json, pathlib, re, sys, time, zoneinfo
root = pathlib.Path(sys.argv[1])
git_dir = pathlib.Path(sys.argv[2])
is_kit = sys.argv[3] == "1"
t0_str = sys.argv[4]
sys.path.insert(0, str(root / "scripts"))

agents = root / "AGENTS.md"
if agents.is_file():
    txt = agents.read_text(encoding="utf-8", errors="replace").replace("\r", "")
    def hval(k):
        m = re.search(rf"(?m)^- {re.escape(k)}: *(.+?)[ \t]*$", txt)
        return "" if not m or m.group(1).startswith("{{") else m.group(1)
    short = hval("Short name")
    if not short:
        m = re.search(r"(?m)^# (.+): agent instructions$", txt)
        name = "" if not m or m.group(1).startswith("{{") else m.group(1)
        short = name.split()[0] if name else "Kit"
    tz_name = hval("Time zone") or "UTC"
    try:
        tz = zoneinfo.ZoneInfo(tz_name)
    except Exception:
        tz = datetime.timezone.utc
    day = datetime.datetime.now(tz).strftime("%Y-%m-%d")
    tag = "project:" + short.lower()
    print(f"TITLE:       {short} · <task, 2-6 words> · {day} (tag {tag}); keep a title that already has this form; steps: .claude/skills/handoff/SKILL.md \"Session names\"")
    print(f"SESSIONS:    where the session tools exist, list the sessions tagged {tag} that wait on the Administrator")

lock_path = root / ".check.lock"
if lock_path.is_file():
    try:
        d = json.loads(lock_path.read_text(encoding="utf-8"))
        if not isinstance(d, dict):
            raise ValueError("not a dict")
        files = d.get("files", {})
        if not isinstance(files, dict):
            raise ValueError("files is not a dict")
        f = [p for p in files if p.startswith("scripts/") and not (root / p).exists()]
        if f:
            if d.get("mode") == "cached":
                print("KIT:         %d kit scripts that .check.lock lists are missing (a fresh clone in package mode): "
                      "run scripts/check.sh --kit-install, then this check-in again" % len(f))
            else:
                print("KIT:         %d tracked kit scripts that .check.lock lists are missing: restore them or run "
                      "scripts/sync_baseline.py" % len(f))
    except (OSError, ValueError):
        print("KIT:         .check.lock cannot be read")

last = (root / git_dir / "check-last") if not git_dir.is_absolute() else (git_dir / "check-last")
if last.is_file():
    txt = last.read_text(encoding="utf-8", errors="replace").strip()
    if txt.startswith("TIME  "):
        txt = txt[6:]
    print("check:       " + txt)

if (root / "scripts/check_lock.py").is_file() and lock_path.is_file():
    import check_lock
    sys.argv = ["check_lock.py", "--status"]
    try:
        check_lock.main()
    except SystemExit as err:
        if err.code not in (None, 0):
            print("warning: %s exited with code %s" % (sys.argv[0], err.code))

if ((root / ".check").is_file() or (root / ".pii-guard").is_file()) and (root / "scripts/check_content.py").is_file():
    import check_content
    sys.argv = ["check_content.py", "--status"]
    try:
        check_content.main()
    except SystemExit as err:
        if err.code not in (None, 0):
            print("warning: %s exited with code %s" % (sys.argv[0], err.code))

if not is_kit and (root / "scripts/check_blocks.py").is_file():
    import check_blocks
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = check_blocks.main(["--placeholders"])
    if rc != 0:
        print("warning: template placeholders remain; replace each {{...}} value by hand")
PYEOF
py_pid=$!

hooks_out=$(fix_hooks)
echo "hooks:       $hooks_out"
merge_driver_line
common_dir=$(git rev-parse --git-common-dir 2>/dev/null || echo .git)
case "$hooks_out" in
  */scripts/git-hooks|*/scripts/git-hooks" (installed now)")
    for h in "$common_dir"/hooks/*; do
      case "$h" in *.sample|*/pre-push) continue ;; esac
      [ -x "$h" ] && echo "warning: $(basename "$h") in .git/hooks is not run while core.hooksPath is set; copy it to scripts/git-hooks or unset core.hooksPath"
    done ;;
esac
echo "branch:      $(git rev-parse --abbrev-ref HEAD)"
echo "head:        $(git rev-parse --short HEAD)"
status_out=$(git status --short)

wait "$fetch_pid" || echo "warning: fetch of origin/main failed"
echo "origin/main: $(git rev-parse --short origin/main 2>/dev/null || echo unknown)"

if counts=$(git rev-list --left-right --count HEAD...origin/main 2>/dev/null); then
  read -r ahead behind <<<"$counts"
  echo "ahead:       $ahead"
  echo "behind:      $behind"
else
  echo "ahead/behind: unknown (shallow clone or no origin/main)"
fi

if [ -n "$status_out" ]; then
  mapfile -t st_lines <<<"$status_out"
  echo "uncommitted: ${#st_lines[@]}"
  printf '%s\n' "$status_out"
else
  echo "uncommitted: 0"
fi
# One writer per repo: list the open PRs and agent branches (scripts/writer_check.sh; read-only, never blocks here).
[ -f scripts/writer_check.sh ] && command -v gh >/dev/null && { bash scripts/writer_check.sh 2>&1 | sed 's/^/writer: /' || true; }
ag_vm_line
wait "$token_pid" 2>/dev/null || true
cat "$token_out"
wait "$lock_pid" 2>/dev/null || true
cat "$lock_out"
wait "$py_pid" 2>/dev/null || true
[ -s "$py_tmp" ] && cat "$py_tmp"
exit 0
