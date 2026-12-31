#!/usr/bin/env bash
# One check command for the repo (AGENTS.md "Commands": Test): the one front door of every check and guard.
# Prevents: a change that reaches main or a pull request with a check not run, or a check that fails and is not seen.
# Two lanes (.claude/skills/deliver/SKILL.md):
#   scripts/check.sh          full lane: everything. Before a merge, on a push to the default branch (pre-push), in the pull-request Action (public repos).
#   scripts/check.sh --fast   fast lane: before a turn ends (its receipt is what the Stop guard wants); a push to another
#                             branch runs only the guards (pre-push push_guards). Self-tests only of the kit scripts that
#                             changed against origin/main, and scripts/check.local.sh gets --fast.
#   scripts/check.sh --kit-self-test   with either lane: also runs the kit-only self-tests (kit.config.json) when their files did not change
# The content check alone (scripts/check_content.py: personal data, secrets, the Administrator's terms, blocked files):
#   scripts/check.sh --content ARGS...   for example --all, --stdin, --range A..B or file names
#   scripts/check.sh --status            the word lists (counts and fingerprints, never the words) and the tier
#   scripts/check.sh --hook              the Claude Code PreToolUse hook (.claude/settings.json); any error blocks
# The checks:
#   1. the self-test of each kit script present (--test; a starter project has fewer), the self-test of a project's
#      own extension files when they have one (scripts/check_content_local.py and scripts/code_standard_gate.py: the
#      file names --test; the full lane always, the fast lane when the file or a file it extends changed), and the
#      code standard (scripts/code_standard.py, when .check.state.json holds its baseline; settings: the `code-` lines of .check;
#      the fast lane lists findings only for files changed against origin/main; the full lane lists all findings),
#   1b. the Python parse and line length: ruff (ruff.toml; a SKIP line when ruff is missing),
#   1c. shellcheck on the shell files the code standard covers. Findings of level "error" fail, the others are WARN lines.
#       A SKIP line when it is missing,
#   1d. bandit on scripts/ and the other Python files outside tests/, and gitleaks on the tracked files (full lane; the scans of .github/workflows/security.yml;
#       a SKIP line when one is missing),
#   1e. the kit package (scripts/kit_package.py --verify), when .check.lock sets "mode": "cached"
#       (scripts/check.sh --kit-install installs it at the lock commit),
#   1f. toolchain pins (scripts/toolchain_check.py): every tool version and action commit in the workflows, check.sh,
#       requirements*.txt and tests/playwright.lock equals toolchain.json (both lanes, where toolchain.json exists),
#   1f2. workflow files (scripts/workflow_check.py): actionlint, each action at a full commit, no continue-on-error on a guard,
#   1f3. app manifest: scripts/paste_bundles.json against the schema of the locked Anax engine (both lanes, in an app),
#   1f4. shell syntax: each tracked shell file parses (bash -n),
#   1g. PS 5.1 types (scripts/check_ps51_types.py): some .NET types are not loaded by Windows PowerShell 5.1 itself.
#       Such a type needs its Add-Type in the file, an imported file or the bundle (both lanes),
#   1h. PowerShell suites (scripts/ps51_suites.py): each one has a run on Windows PowerShell 5.1 (both lanes),
#   1i. PnP calls (scripts/Find-PnPCallFault.ps1): with powershell.exe on Windows; elsewhere a quick look with pwsh,
#   3. the project log check (full tier),
#   4. the content check of all tracked files (when the settings file .check exists).
#      In GitHub Actions with no name list: every check but the names. The job ps51 (the kit: content-check) checks the names.
#      With --no-content the caller does it: the pre-push hook scans files and pushed commits in one run.
#   5. the fleet format (scripts/fleet_harvest.py --check), when .check has the line `fleet: on`,
#   5b. the site's shared parts (scripts/build_site.py --check: index.html says what README.md's site sections say;
#      a project's own kinds in scripts/build_site_local.py), when README.md has a `<!-- site:` mark,
#   5b2. USAF palette (usaf_palette.py), the app HTML build and the UI checks from the Anax engine lock
#      (scripts/anax_stub.py html --check and ui: check_app_ui.py, check_app_playwright.py, check_app_layout.py; the
#      engine repo runs its own copies), fleet-first reuse (check_fleet_reuse.py), and Teams card freshness
#      (build_teams_card.py --check),
#   5c. the steps a person follows (scripts/check_instructions.py), both lanes, when .check has `audit-instructions:`
#      lines (else on README.md); a project's own module: scripts/check_instructions_local.py,
#   5c2. the links and plans in the docs (scripts/check_docs.py) and the text that people read (scripts/plain_text.py): both lanes,
#   5d. the app tiles (scripts/tile_check.py: each tile file is the kit's, the repo of a mark holds every tile a role
#      names, no retired tile), when docs/brand/tiles.json exists,
#   5d2. the generated marks (scripts/marks.py --check: each derived mark is what the maker writes from its master), both
#      lanes, when docs/brand/marks/marks.json exists (the kit). Prevents: a generated mark that the maker would overwrite,
#      e.g. the delta ring reverting to 90 arcs,
#   5d3. the README art (scripts/readme_art.py --check: banner, button and marker agree with social-cards.json and usaf.json),
#      both lanes, when docs/assets/readme/ and the script exist (the kit),
#   5e. the README script links (scripts/readme_script_check.py: N raw .txt links on README.md, none other in go.md and the
#      step files; with N = 1 the standard script block), both lanes, when .check has the line `readme-scripts: <N>`,
#   5e2. go.md is the page of the newest round and meets the round standard (scripts/check_round.py), both lanes.
#      It needs a go.md here or on origin/main. It runs when go.md, docs/ROUND*.md or rounds/ changed.
#      When go.md has a size line, a change of the round PROJECT.md or of a round source also starts it,
#   5e3. the tutorial of the app is true (scripts/check_tutorial.py, both lanes; scripts/play_tutorial.py in a browser, a SKIP line when
#      it is missing), when app/src or engine/admin/src exists: a changed feature is red until its sentences have a new answer,
#   5f. only a release changes KIT_VERSION or docs/CHANGELOG.md (scripts/release_guard.py), both lanes, when docs/changes/
#      exists (the kit),
#   6. scripts/check.local.sh, when it exists: this project's own tests (SKIP when missing: the review gate in
#      .claude/skills/deliver/SKILL.md then guards main). It gets CHECK_DOCS_ONLY=1 on a docs-only full run (only pure
#      docs markdown changed against origin/main, CHECK_ALL not 1), else 0; check.sh sets it and ignores a value from
#      the environment. check.local.sh run alone must treat a missing value as 0. No app skips a test on 1 yet: that
#      waits for plan docs/plans/2026-12-17-simple-fleet-checks.md PR 5 (a docs-only run's stamp and receipt say "docs").
# The checks run in parallel: each one works on its own temporary files. CHECK_SERIAL=1 runs them one at a time.
# At most CHECK_JOBS steps run at once (default: the core count). CHECK_SHARD=i/n runs only shard i of n of the steps
# (the CI matrix of .github/workflows/check.yml; the n shards together run each step once; a shard writes no stamp).
# Prints one PASS/WARN/FAIL/SKIP line per check, the output of each failed check (every FAIL line and the last 200 lines;
# a soft WARN step: the last 25 lines). Then a TIME line: wall time and the 3 slowest checks. Then a WARNED line: it names the
# soft steps that found something. The last line is "CHECK PASS" or "CHECK FAIL".
# Exit 0 only when no check failed. Needs bash, git and python3.
# Network: none itself, except in an app with HTML pages: scripts/anax_stub.py fetches the locked Anax files from GitHub
#   (once per lock; .anax-cache keeps them; scripts/anax_warm.py fills it first, alone). A project's
#   scripts/check.local.sh may use the network for its own tests.
# Writes: .git/check-pass and .git/check-last (the stamp and the last TIME line); with --record the time baselines in
#   .check.state.json; temporary folders.
# Credentials: none; the content check reads the word lists from an environment variable or a file (scripts/check_content.py).
# Stamp: a lane that passes on a clean tree writes "<lane> <commit>" to .git/check-pass. With --cached, a run on the
# same commit and a clean tree passes at once (the full stamp covers both lanes). Never write the stamp by hand.
# Receipt: the same pass also writes "<tree sha of HEAD> <lane> PASS" to .git/check-receipt; scripts/deliver.py merge
# refuses a pull request whose head tree is not the receipt's tree (a changed tree needs a new check run).
# A docs-only full run (CHECK_DOCS_ONLY=1, below) names its lane "docs" in the stamp and the receipt, never "full": it
# skipped self-tests (and an app's check.local.sh may skip tests), so it must not read as a full test run. A full
# --cached run does not accept a "docs" stamp; scripts/deliver.py merge prints a WARN line for a receipt that is not "full".
# Self-test (temporary repos, no network): scripts/check.sh --test (runs scripts/check_sh_test.sh; kit only: a project
# has no such file, and --test then says so and exits 0)
set -uo pipefail
# PowerShell 7 sends usage data to a public host at start and asks for a new version. Every pwsh that a step starts gets these two.
# (Hard rule 2: no outbound call that the work does not need; fleet audit 2026-12-14, item 4).
export POWERSHELL_TELEMETRY_OPTOUT=1 POWERSHELL_UPDATECHECK=Off
self="$(cd "$(dirname "$0")" && pwd -P)/$(basename "$0")"
# The content check's own modes: before any "cd", so they work from any folder (the hook also runs outside a repo).
case "${1:-}" in
  --hook) python3 "$(dirname "$self")/check_content.py" --hook && exit 0; exit 2 ;;  # any failure blocks the tool call
  --status) exec python3 "$(dirname "$self")/check_content.py" --status ;;
  --content) shift; exec python3 "$(dirname "$self")/check_content.py" "$@" ;;
esac
# The self-test lives in scripts/check_sh_test.sh (kit 16.0.0), a kit-only file (sync_baseline.KIT_ONLY_FILES).
if [ "${1:-}" = "--test" ]; then
  [ -f "$(dirname "$self")/check_sh_test.sh" ] && exec bash "$(dirname "$self")/check_sh_test.sh"
  echo "SKIP  check.sh self-test: kit only (scripts/check_sh_test.sh is not in a project)"; exit 0
fi
# Git gives a hook GIT_DIR and friends (in a linked worktree they point at the real repo). The self-tests make
# temporary repos with "git init" and "git commit": with those variables set they would write into that repo.
# Unset them first, so the top folder is found from the current folder (a hook starts at the top of its worktree).
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_PREFIX GIT_COMMON_DIR GIT_IMPLICIT_WORK_TREE
cd "$(git rev-parse --show-toplevel)" || exit 1
[ -f scripts/check.sh ] || { echo "CHECK FAIL: $(pwd) is not the top folder of a repo with scripts/check.sh" >&2; exit 1; }


lane=full cached=0 pii=1 kitinstall=0 kitself=0
for a in "$@"; do
  case "$a" in
    --fast) lane=fast ;;
    --cached) cached=1 ;;
    --no-content) pii=0 ;;
    --kit-install) kitinstall=1 ;;
    --kit-self-test) kitself=1 ;;
    *) echo "usage: scripts/check.sh [--fast] [--cached] [--no-content] [--kit-self-test] | --kit-install | --content ARGS... | --status | --hook" >&2; exit 2 ;;
  esac
done
# CHECK_SHARD=i/n (S2, plan 2026-12-05): run only shard i of n of the steps (the CI matrix); unset: every step.
shard_i=0 shard_n=0
if [ -n "${CHECK_SHARD:-}" ]; then
  if [[ "$CHECK_SHARD" =~ ^([1-9][0-9]*)/([1-9][0-9]*)$ ]] && [ "${BASH_REMATCH[1]}" -le "${BASH_REMATCH[2]}" ]; then
    shard_i="${BASH_REMATCH[1]}" shard_n="${BASH_REMATCH[2]}"
  else
    echo "usage: CHECK_SHARD=i/n with 1 <= i <= n (got: $CHECK_SHARD)" >&2; exit 2
  fi
fi
unset CHECK_SHARD  # a self-test that runs this script in a temporary repo runs every step there

gitdir="$(git rev-parse --git-dir)"
stamp="$gitdir/check-pass"
head="$(git rev-parse HEAD 2>/dev/null || echo none)"
# true when the work tree has no changes; a git error is not "clean"
clean() { local s; s="$(git status --porcelain 2>/dev/null)" || return 1; [ -z "$s" ]; }
# Cached/package mode (scripts/kit_package.py): enabled ONLY when .check.lock explicitly sets "mode": "cached".
# A missing tracked kit script in a vendored repo must fail check_lock.py, never trigger --kit-install.
pkg_mode() {
  [ -f .check.lock ] && python3 -c 'import json, sys
try: d = json.load(open(".check.lock", encoding="utf-8"))
except Exception: sys.exit(1)
sys.exit(0 if isinstance(d, dict) and d.get("mode") == "cached" else 1)'
}
# Per-SHA cache directory (~/.cache/archimedes-kit/<sha>/): zero global pip collisions across multi-repo workspaces.
kit_cache_dir() {
  local sha
  sha="$(python3 -c 'import json; print(json.load(open(".check.lock")).get("commit",""))' 2>/dev/null)" || return 1
  sha="${sha%$'\r'}"; [ -n "$sha" ] || return 1  # Python on Windows ends a line with CR LF
  printf '%s/%s' "${ARCHIMEDES_KIT_CACHE:-$HOME/.cache/archimedes-kit}" "$sha"
}
# The kit package's command: per-SHA cache first, else archimedes-kit on PATH, else its module.
kit() {
  local cdir; cdir="$(kit_cache_dir 2>/dev/null)" || cdir=""
  if [ -n "$cdir" ] && [ -d "$cdir/archimedes_kit" ]; then
    PYTHONPATH="$cdir" python3 -m archimedes_kit.kit_package "$@"
  elif command -v archimedes-kit >/dev/null; then
    archimedes-kit "$@"
  else
    python3 -m archimedes_kit.kit_package "$@"
  fi
}
# ci_tools: in GitHub Actions, the pinned actionlint for the step "workflow files" and, on Linux, gitleaks (from github.com;
# version and SHA-256 in toolchain.json). A failed download or a wrong hash prints its FAIL line here, and the step "workflow files" is then red (also "gitleaks").
ci_tools() {
  [ "${GITHUB_ACTIONS:-}" = true ] && [ -n "${RUNNER_TEMP:-}" ] && [ -d .github/workflows ] && [ -f scripts/workflow_check.py ] || return 0
  python3 -I scripts/workflow_check.py --install "$RUNNER_TEMP/actionlint" || true
}
# --kit-install: in package/cached mode, install archimedes-kit into the isolated per-SHA cache and write the kit scripts.
if [ "$kitinstall" = 1 ]; then
  # Without Python, pkg_mode cannot read the lock: that is no "not used", and the job must not go on.
  python3 -c 'pass' >/dev/null 2>&1 || { echo "FAIL  could not start python3, so the kit package is not installed"; exit 1; }
  pkg_mode || { echo 'KIT PACKAGE: not used (.check.lock does not set "mode": "cached")'; ci_tools; exit 0; }
  read -r c kit_url < <(python3 -c 'import json, os
lock = json.load(open(".check.lock"))
url = lock.get("kit_url") or (json.load(open("kit.config.json")).get("kit_url") if os.path.isfile("kit.config.json") else None)
if not url: raise SystemExit("missing kit_url in .check.lock or kit.config.json")
print(lock["commit"], url)') || exit 1
  kit_url="${kit_url%$'\r'}"; u="git+${kit_url}@$c"
  cdir="${ARCHIMEDES_KIT_CACHE:-$HOME/.cache/archimedes-kit}/$c"
  if [ ! -d "$cdir/archimedes_kit" ]; then
    mkdir -p "$(dirname "$cdir")"
    ctmp="$(mktemp -d "${cdir}.tmp.XXXXXX")"
    if ! o="$(python3 -m pip install -q --no-deps --target "$ctmp" "$u" 2>&1)"; then
      if grep -q 'externally-managed-environment' <<<"$o"; then
        echo "KIT PACKAGE: pip refuses the system Python (PEP 668); retrying with --break-system-packages"
        python3 -m pip install -q --no-deps --break-system-packages --target "$ctmp" "$u" || { rm -rf "$ctmp"; exit 1; }
      else
        rm -rf "$ctmp"; printf '%s\n' "$o"; exit 1
      fi
    fi
    mv -T "$ctmp" "$cdir" 2>/dev/null || rm -rf "$ctmp"
  fi
  kit --install || exit $?
  ci_tools
  exit 0
fi
# A fresh clone in package mode (plan docs/plans/2026-12-18-content-last-and-auto-kit-install.md; the Administrator,
# 2026-12-18): every untracked kit script the lock lists is missing, so run --kit-install once and say so. A present
# file (edited or not) is never overwritten: then the "kit package" step FAILs as before. Not in CI (its workflows run
# --kit-install as a step), not with CHECK_NO_AUTO_KIT set (the self-test), only in a full run without --cached (never
# from the Stop guard's fast lane), and once per lock commit: a failed try leaves a stamp in .git/ and is not retried.
autokit_stamp="$gitdir/kit-auto-install-failed"
if [ -z "${CHECK_NO_AUTO_KIT:-}" ] && [ -z "${GITHUB_ACTIONS:-}" ] && [ "$lane" = full ] && [ "$cached" = 0 ] && pkg_mode \
    && ! { [ -f "$autokit_stamp" ] && [ "$(cat "$autokit_stamp")" = "$(kit_cache_dir 2>/dev/null)" ]; } && python3 -I - <<'PY'
import json, os, subprocess, sys
lock = json.load(open(".check.lock", encoding="utf-8"))
files = lock.get("files") if isinstance(lock.get("files"), dict) else {}
want = sorted(k for k in files if k.startswith("scripts/"))
out = subprocess.run(["git", "ls-files", "-z", "--", *want], capture_output=True, text=True, check=True).stdout if want else ""
tracked = set(out.split("\0"))
untracked = [f for f in want if f not in tracked]
sys.exit(0 if untracked and not any(os.path.lexists(f) for f in untracked) else 1)
PY
then
  echo "KIT PACKAGE: not installed (fresh clone): running scripts/check.sh --kit-install once"
  if ! CHECK_NO_AUTO_KIT=1 bash scripts/check.sh --kit-install; then
    kit_cache_dir 2>/dev/null > "$autokit_stamp" || true
    echo 'KIT PACKAGE: the install failed (above; not tried again for this lock commit); the "kit package" step names the fix'
  fi
fi
if [ "$cached" = 1 ] && [ -f "$stamp" ] && clean && { ! pkg_mode || kit --verify >/dev/null 2>&1; }; then
  read -r s_lane s_head <"$stamp" || true
  if [ "${s_head:-}" = "$head" ] && { [ "${s_lane:-}" = full ] || [ "$lane" = fast ]; }; then
    echo "CHECK PASS (cached: the $s_lane lane passed on ${head:0:7}, clean tree)"
    exit 0
  fi
fi

# microseconds; whole seconds where bash has no EPOCHREALTIME (bash 3)
now() {
  if [ -n "${EPOCHREALTIME:-}" ]; then printf '%s' "${EPOCHREALTIME/[.,]/}"; else printf '%s000000' "$(date +%s)"; fi
}
# secs MICROSECONDS: print them as seconds with one decimal
secs() { printf '%d.%d' $(($1 / 1000000)) $((($1 % 1000000) / 100000)); }

# Fast lane: the files that differ from the merge base with the default branch, uncommitted and untracked ones included.
# Full lane on a branch whose only changes are pure docs files (docs/*.md, .agents/rules/*.md, docs images, and
# README.md, LICENSE and go.md at the root; excluding docs/brand/, docs/account-skills/, docs/templates/ and docs/rules/,
# as in the CI docs-only step): skip unchanged script self-tests unless CHECK_ALL=1.
# Three self-tests read the whole kit tree (the sync tests copy it; test_role_word_reaches_every_synced_file
# reads each file a project keeps): their "@kit-tree" dependency runs them unless each changed doc is kit_doc.
# A docs-only run records no baselines and compares no wall time.
changed="*all*"
docs_only=0 kittree=0
# kit_doc PATH: true for a kit-only doc that a synced project never gets
kit_doc() {
  case "$1" in
    docs/reviews/README.md) return 1 ;;
    docs/reviews/*|docs/changes/*|docs/CHANGELOG.md|docs/KIT_HANDOFF.md|docs/FILES.md|docs/tools.md|docs/fleet.md) return 0 ;;
    docs/threat-model.md) return 0 ;;
  esac
  return 1
}
# List files changed against origin/main (or origin/master) plus untracked files.
diff_from_base() {
  local r base
  for r in origin/main origin/master; do
    if base="$(git merge-base HEAD "$r" 2>/dev/null)"; then
      { git diff --name-only --no-renames "$base"; git ls-files -o --exclude-standard; } 2>/dev/null | sort -u
      return 0
    fi
  done
  return 1
}
if [ "$lane" = fast ]; then
  if out="$(diff_from_base)"; then changed="$out"; fi
elif [ "${CHECK_ALL:-}" != 1 ]; then
  if out="$(diff_from_base)" && [ -n "$out" ] && ! grep -Evq '^((docs/|\.agents/rules/).*\.md|docs/.*\.(png|jpe?g|gif|webp)|README\.md|LICENSE|go\.md)$' <<<"$out" \
       && ! grep -Eq '^docs/(brand|account-skills|templates|rules)/' <<<"$out"; then
    changed="$out"
    docs_only=1
    while IFS= read -r f; do kit_doc "$f" || kittree=1; done <<<"$out"
  fi
fi
# CHECK_DOCS_ONLY for scripts/check.local.sh: 1 on a docs-only full run (above), else 0. check.sh always sets it and
# overrides a value from the environment, so a caller cannot turn on the docs-only skip of an app's tests.
export CHECK_DOCS_ONLY="$docs_only"
# true when the lane is full, the base is unknown, or one of the named files (or this script) changed
# (a bash pattern match on the newline-framed list: no process per file)
nl=$'\n'
# Return 0 if any given path is in the changed-files list.
touched() {
  [ "$changed" = "*all*" ] && return 0
  local p
  for p in scripts/check.sh "$@"; do
    [ "$p" = @kit-tree ] && { [ "$kittree" = 1 ] && return 0; continue; }  # docs-only full lane: a doc a project keeps
    case "$nl$changed$nl" in *"$nl$p$nl"*) return 0 ;; esac
  done
  return 1
}

if ! tmp="$(mktemp -d)" || [ ! -d "$tmp" ]; then echo "CHECK FAIL: no temporary folder (mktemp failed)"; exit 1; fi
trap 'rm -rf "$tmp"' EXIT
n=0 pass=0 fail=0 skip=0 untested=0
names=()
t0="$(now)"; t0s=$SECONDS

# At most max_jobs steps at once (default: the core count; CHECK_JOBS=N sets it): 50 steps started together thrash a
# 2-core machine (114 s against 31 s on 4 cores, plan 2026-12-05 F3). Bash before 4.3 has no "wait -n": no cap there.
max_jobs="${CHECK_JOBS:-$(nproc 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)}"
case "$max_jobs" in ''|*[!0-9]*) max_jobs=4 ;; esac
(( BASH_VERSINFO[0] > 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] >= 3) )) || max_jobs=0
# One run-wide deadline: CHECK_DEADLINE seconds after the start (default 900; 0 = off). A step that is still running then
# is a FAIL named in the output, so a stuck step ends the run before the CI job limit (20 minutes) and is never silent.
deadline_s="${CHECK_DEADLINE:-900}"
case "$deadline_s" in ''|*[!0-9]*) deadline_s=900 ;; esac
expired=0
running_n=0
# count_running: set running_n to how many started steps (1..n) have no .rc file yet. A plain loop: no fork per poll.
count_running() {
  local j
  running_n=0
  for ((j = 1; j <= n; j++)); do [ -f "$tmp/$j.rc" ] || running_n=$((running_n + 1)); done
}
# tree_pids PID: print every descendant of PID, deepest first. Needs pgrep; without it (Git for Windows) nothing is printed,
# so only the job itself is killed and a child process of a stuck step can stay alive until the CI job ends.
tree_pids() {
  local c
  command -v pgrep >/dev/null 2>&1 || return 0
  for c in $(pgrep -P "$1" 2>/dev/null); do tree_pids "$c"; echo "$c"; done
}
# expire_steps: the deadline has passed. First record the steps with no .rc file, then stop the jobs (the job first, so it
# cannot write its own .rc; then its child processes), then give every recorded step rc 124 and a TIMEOUT line, whatever
# .rc file has appeared since (a killed step can leave an empty or 143 .rc file).
expire_steps() {
  local j p kids="" open=()
  expired=1
  for ((j = 1; j <= n; j++)); do [ -f "$tmp/$j.rc" ] || open+=("$j"); done
  for p in $(jobs -p); do kids+=" $(tree_pids "$p")"; kill "$p" 2>/dev/null; done
  # shellcheck disable=SC2086
  [ -z "${kids// /}" ] || kill $kids 2>/dev/null
  for p in $(jobs -p); do { wait "$p"; } 2>/dev/null; done
  for j in ${open[@]+"${open[@]}"}; do
    echo "TIMEOUT: ${names[j]} was still running after $deadline_s s (CHECK_DEADLINE)" >>"$tmp/$j.out"
    echo "124 $((deadline_s * 1000000))" >"$tmp/$j.rc"
  done
  return 0
}
# wait_below LIMIT: poll until fewer than LIMIT steps run (0 = none); at the deadline expire the unfinished steps instead
wait_below() {
  local limit="$1"
  while :; do
    count_running
    [ "$running_n" -ge "$limit" ] && [ "$expired" = 0 ] || return 0
    if [ "$deadline_s" -gt 0 ] && [ $((SECONDS - t0s)) -ge "$deadline_s" ]; then expire_steps; return 0; fi
    sleep 0.2 2>/dev/null || sleep 1
  done
}
# mine NAME: true when this run owns the step NAME. With no CHECK_SHARD every step is its own; with CHECK_SHARD=i/n
# the heaviest steps go to fixed shards and every other step (a SKIP line too) goes round-robin, in the order of this
# file, so the n shards together run each step exactly once (scripts/check_sh_test.sh proves it).
k=0 seen=""
# Return 0 if the current step belongs to the active CHECK_SHARD. It notes every step name first (for step_list below).
mine() {
  seen+="${1%% (*}"$'\n'
  [ "$shard_n" = 0 ] && return 0
  local s
  case "$1" in
    "check.sh self-test") s=1 ;;
    "cli_tests self-test"|"check_content self-test") s=2 ;;
    "code_standard self-test"|"token_log self-test"|"merge_rows self-test") s=3 ;;
    *) k=$((k + 1)); s=$(( (k - 1) % shard_n + 1 )) ;;
  esac
  [ "$s" -le "$shard_n" ] || s=$(( (s - 1) % shard_n + 1 ))  # fewer shards than pins
  [ "$s" = "$shard_i" ]
}
# start NAME COMMAND...: start the check in the background (when max_jobs run, first wait for one to end)
start() {
  local name="$1" i; shift
  if [ "$max_jobs" -gt 0 ]; then wait_below "$max_jobs"; fi
  n=$((n + 1)); i=$n; names[i]="$name"
  if [ "$expired" = 1 ]; then  # the deadline has passed: this step never starts and fails
    echo "TIMEOUT: $name was not started: the deadline of $deadline_s s had passed (CHECK_DEADLINE)" >"$tmp/$i.out"; echo "124 0" >"$tmp/$i.rc"; return 0
  fi
  (
    s="$(now)"
    "$@" >"$tmp/$i.out" 2>&1; rc=$?
    echo "$rc $(( $(now) - s ))" >"$tmp/$i.rc"
  ) &
  if [ "${CHECK_SERIAL:-}" = 1 ]; then wait_below 1; fi
  return 0
}
# run NAME COMMAND...: start the check when this run owns it; results are collected below
run() { mine "$1" || return 0; start "$@"; }
skips=()
# skip NAME REASON: record a SKIP line for the summary (when this run owns the step)
skip() { mine "$1" || return 0; skips+=("SKIP  $1 ($2)"); skip=$((skip + 1)); }
# no_tool NAME WHY: the program of a step is missing: a SKIP line on a person's computer, red in GitHub Actions
no_tool() {
  if [ "${GITHUB_ACTIONS:-}" = true ]; then run "$1" bash -c 'echo "FAIL  $1"; exit 2' _ "$2"; else skip "$1" "$2"; fi
}
# needed: one line for each script, "path: the scripts that it imports", also through another script (check_settings.py --imports).
# Only a lane that looks at the changed files reads it. When the call fails it is empty, and then every self-test runs.
needed=
if [ "$changed" != "*all*" ]; then needed="$nl$(python3 scripts/check_settings.py --imports 2>/dev/null || echo failed)$nl"; needed="${needed//$'\r'/}"; fi
case "$needed" in *"$nl"failed"$nl"*) needed= ;; esac
# selftest NAME FILE [MORE FILES IT DEPENDS ON...] -- COMMAND...: run a script's self-test when the lane needs it. The files that a
# named script or the script of the command imports count too. So name only what no import line shows. Examples: data files, a script
# that a test starts as a program, a script that is loaded by its path (scripts/*_local.py, scripts/code_standard_gate.py).
selftest() {
  local name="$1" file="$2" deps=() p imports; shift
  while [ "$1" != "--" ]; do deps+=("$1"); shift; done; shift
  [ -f "$file" ] || return 0  # absent: not in this tier
  mine "$name self-test" || return 0
  for p in "${deps[@]}" "$@"; do
    case "$needed" in *"$nl$p: "*) imports="${needed#*"$nl$p: "}"; read -r -a imports <<< "${imports%%"$nl"*}"; deps+=("${imports[@]}") ;; esac
  done
  if [ "$changed" != "*all*" ] && [ -z "$needed" ]; then deps=("*"); fi
  if [[ " ${deps[*]} " == *" * "* ]] || touched "${deps[@]}"; then start "$name self-test" "$@"; else untested=$((untested + 1)); fi
}

# The steps below and the project checks run in parallel and all read .anax-cache: fill it once first, alone
# (scripts/anax_warm.py), so no two steps download into it at once (Windows: os.replace fails with WinError 5). Warm,
# this takes about 0.1 s. Its result is not a verdict: when it fails, each step fetches again and reports the FAIL itself.
# Every app with a lock warms (the locked UI checks and FR-6 read the cache too, kit v2.2.0).
if [ -f scripts/anax_warm.py ] && [ -f scripts/anax.lock.json ] && [ ! -f engine/app_html.py ]; then
  python3 scripts/anax_warm.py --app-root . >"$tmp/anax-warm.out" 2>&1 \
    || echo "NOTE  anax warm-up failed: app steps fetch again; locked UI-check steps (never fetch) fail: $(tail -n 1 "$tmp/anax-warm.out")"
fi
# PowerShell suites (docs/rules/powershell-tests.md): each one runs once, on Windows PowerShell 5.1, in the ps51 job.
# scripts/ps51_suites.py fails for a suite that no such run has. In CI (GITHUB_ACTIONS or CI set; a manual run too)
# this script exports CHECK_PS_BY_PS51=1: the project's check.local.sh starts no PowerShell suite. CHECK_PS51_SUITES has their names.
suites=""
if [ -f scripts/ps51_suites.py ]; then
  if [ "${GITHUB_ACTIONS:-}" = true ] || [ -n "${CI:-}" ]; then
    suites="$(python3 scripts/ps51_suites.py --list)" || suites=""; suites="${suites//$'\r'/}"
  fi
fi
if [ "${GITHUB_ACTIONS:-}" = true ] || [ -n "${CI:-}" ]; then
  export CHECK_PS_BY_PS51=1 CHECK_PS51_SUITES="$suites"
  echo "NOTE  the ps51 job runs these PowerShell suites on Windows PowerShell 5.1, so this run starts none: ${suites:-(none found)}"
else
  unset CHECK_PS_BY_PS51 CHECK_PS51_SUITES
  if [ "${OS:-}" != Windows_NT ] && command -v pwsh >/dev/null 2>&1 && [ -n "$(git ls-files 'tests/*.ps1' | head -n 1)" ]; then
    echo "NOTE  PowerShell suites here run on pwsh 7: a quick look, not proof. The proof is the ps51 job (Windows PowerShell 5.1)."
  fi
fi
# The project checks start before every other step (2026-12-30): they are the longest step, and CHECK_DEADLINE counts from the start of
# this run. Started last, they lost 134 to 187 s of the 1,080 s on the Windows runner, and Ion's then timed out.
if [ -f scripts/check.local.sh ]; then
  if [ "$lane" = fast ]; then
    run "project checks (check.local.sh --fast)" bash scripts/check.local.sh --fast
  else
    run "project checks (check.local.sh)" bash scripts/check.local.sh
  fi
else
  skip "project checks" "no scripts/check.local.sh: no project tests yet; the review gate guards main (.claude/skills/deliver/SKILL.md)"
fi
[ -f scripts/ps51_suites.py ] && run "ps51 suites" python3 scripts/ps51_suites.py

# The heaviest self-tests start first: with at most max_jobs steps at once, a long step started last sets the wall time.
# Kit only: each guard ends with a nonzero exit on a bad sample, and its self-test sees a broken rule.
[ -f scripts/guard_exit_test.py ] && selftest guard_exit scripts/guard_exit_test.py @kit-tree scripts/*.py docs/brand/*.json .claude/settings.json \
  -- python3 scripts/guard_exit_test.py
# Kit only: the command-line tests of the sync, drift and lock scripts (a sync never copies them to a project).
# With pytest-xdist installed they run in parallel (38 s to 10 s on 4 cores, 2026-12-03); else serially with unittest.
cli_tests() { (cd scripts && if python3 -c 'import xdist.plugin' 2>/dev/null; then
  python3 -m pytest -q -n auto -p no:cacheprovider sync_test.py check_lock_cli_test.py drift_cli_test.py release_guard_test.py
  else echo "WARN  cli_tests: pytest-xdist missing; running serial unittest fallback (pip install pytest==9.1.1 pytest-xdist==3.8.0)"
    python3 -m unittest -q sync_test check_lock_cli_test drift_cli_test release_guard_test; fi); }
[ -f scripts/sync_test.py ] && selftest cli_tests scripts/sync_test.py @kit-tree scripts/*_cli_test.py scripts/sync_baseline.py \
  scripts/sync_merge.py scripts/drift.py scripts/check_lock.py scripts/check_blocks.py scripts/kit_config.py \
  scripts/build_site.py -- cli_tests
# This script's own self-test (not inside that self-test: it runs this script in temporary repos): scripts/check_sh_test.sh.
[ -z "${CHECK_IN_TEST:-}" ] && [ -f scripts/check_sh_test.sh ] && selftest check.sh scripts/check.sh scripts/check_sh_test.sh -- bash scripts/check_sh_test.sh
# The kit and Anax run their own UI-check files; an app runs the copies its Anax lock pins (kit v2.2.0, see "usaf palette").
own_ui_files() { [ -f kit.config.json ] || [ -f engine/app_html.py ]; }
# A repo with app pages.
has_ui() { compgen -G 'app/*.html' || compgen -G 'app/src/*.manifest.json' || compgen -G 'engine/admin/*.html'; } >/dev/null
selftest stop_check scripts/stop_check.py -- python3 scripts/stop_check.py --test
[ -f scripts/worker_guard_scan_samples.json ] && selftest worker_guard scripts/worker_guard.py scripts/worker_guard_scan_samples.json scripts/guard_bypass_corpus.json \
  -- python3 scripts/worker_guard.py --test
selftest log_check scripts/log_check.py -- python3 scripts/log_check.py --test
# A script whose cases or parts live in sibling modules lists them, so the fast lane reruns its self-test when they change.
[ -f scripts/check_settings_test.py ] && selftest check_settings scripts/check_settings.py -- python3 scripts/check_settings.py --test
[ -f scripts/token_log_test.py ] && selftest token_log scripts/token_log.py -- python3 scripts/token_log.py --test
[ -f scripts/skill_slice_guard_test.py ] && selftest skill_slice_guard scripts/skill_slice_guard.py scripts/skill_slice_guard_test.py .claude/settings.json \
  -- python3 scripts/skill_slice_guard_test.py
[ -f scripts/preview_guard_test.py ] && selftest preview_guard scripts/preview_guard.py scripts/preview_guard_test.py .claude/settings.json \
  -- python3 scripts/preview_guard_test.py
[ -f scripts/agy_pretool_guard_test.py ] && selftest agy_pretool_guard scripts/agy_pretool_guard.py scripts/agy_pretool_guard_test.py .agents/hooks.json \
  -- python3 scripts/agy_pretool_guard_test.py
[ -f scripts/agy_stop_guard_test.py ] && selftest agy_stop_guard scripts/agy_stop_guard.py scripts/agy_stop_guard_test.py \
  .agents/hooks.json .claude/settings.json scripts/check_content.py -- python3 scripts/agy_stop_guard_test.py
[ -f scripts/deliver_gate.py ] && selftest deliver_gate scripts/deliver_gate.py scripts/check_content.py -- python3 scripts/deliver_gate.py --test
[ -f scripts/docs_only_ci_test.py ] && [ -f .github/workflows/reusable-ps51.yml ] && selftest docs_only_ci scripts/docs_only_ci_test.py scripts/docs_only.sh .github/workflows/reusable-ps51.yml \
  .github/workflows/reusable-local-checks.yml -- python3 scripts/docs_only_ci_test.py
# Kit only: the baseline sync of the fleet test (scripts/fleet_test.sh); one case runs the v2.1.0 sync in a temp repo.
[ -f scripts/fleet_base_sync.py ] && selftest fleet_base_sync scripts/fleet_base_sync.py -- python3 scripts/fleet_base_sync.py --test
# Kit only (fleet_base_sync.py marks the kit): the lint runner (T1) self-test; a SKIP line when pwsh or PSScriptAnalyzer
# 1.23.0 (the fleet version, which ps_lint.sh requires) is missing, e.g. a hosted runner with another version.
if [ -f scripts/ps_lint.sh ] && [ -f scripts/fleet_base_sync.py ]; then
  if [ "${GITHUB_ACTIONS:-}" = true ]; then skip "lint self-test" "the workflow kit-ps51 runs it on Windows PowerShell 5.1"
  elif command -v pwsh > /dev/null && { grep -q "ModuleVersion = '1.23.0'" "${PSSA:-/opt/psmods/PSScriptAnalyzer/PSScriptAnalyzer.psd1}" 2> /dev/null \
      || pwsh -NoProfile -NonInteractive -Command 'if (Get-Module -ListAvailable PSScriptAnalyzer | Where-Object { "$($_.Version)" -eq "1.23.0" }) { exit 0 }; exit 1' > /dev/null 2>&1; }; then
    selftest lint scripts/ps_lint.sh PSScriptAnalyzerSettings.psd1 -- bash scripts/ps_lint.sh --test
  else skip "lint self-test" "pwsh or PSScriptAnalyzer 1.23.0 is missing"; fi
fi
[ -f scripts/toolchain_check.py ] && selftest toolchain_check scripts/toolchain_check.py -- python3 scripts/toolchain_check.py --test
[ -f scripts/workflow_check.py ] && selftest workflow_check scripts/workflow_check.py toolchain.json -- python3 scripts/workflow_check.py --test
[ -f scripts/ps51_suites.py ] && selftest ps51_suites scripts/ps51_suites.py -- python3 scripts/ps51_suites.py --test
[ -f scripts/check_ps51_types.py ] && selftest check_ps51_types scripts/check_ps51_types.py -- python3 scripts/check_ps51_types.py --test
[ -f scripts/check_built_strings.py ] && selftest check_built_strings scripts/check_built_strings.py -- python3 scripts/check_built_strings.py --test
[ -f scripts/check_docs.py ] && selftest check_docs scripts/check_docs.py -- python3 scripts/check_docs.py --test
[ -f scripts/plain_text_test.py ] && selftest plain_text scripts/plain_text.py scripts/plain_text_test.py -- python3 scripts/plain_text.py --test
[ -f scripts/plugin_skills.py ] && selftest plugin_skills scripts/plugin_skills.py -- python3 scripts/plugin_skills.py --test
[ -f scripts/merge_rows_test.py ] && selftest merge_rows scripts/merge_rows.py scripts/merge_rows_test.py -- python3 scripts/merge_rows_test.py
selftest synced_hooks scripts/synced_hooks_test.py @kit-tree scripts/sync_baseline.py scripts/sync_merge.py scripts/skill_slice_guard.py scripts/stop_check.py \
  scripts/first_use_check.py scripts/check_instructions.py scripts/check_content.py .claude/settings.json .agents/hooks.json .agents/rules/*.md \
  scripts/ag_setup.sh scripts/kit_package.py scripts/session_checkin.sh scripts/agy_pretool_guard.py scripts/agy_stop_guard.py -- python3 scripts/synced_hooks_test.py
[ -f scripts/code_standard_test.py ] && selftest code_standard scripts/code_standard.py -- python3 scripts/code_standard.py --test
selftest timeline scripts/timeline.py -- python3 scripts/timeline.py --test  # it imports log_check
[ -f scripts/check_content_test.py ] && selftest check_content scripts/check_content.py -- python3 scripts/check_content.py --test
# The NIPR guard (AGENTS.md "NIPR code safety"; DEC-NIPR): its self-test always; its scan where .check has
# `nipr-safe: on` or `dod-security: on`, also through `preset: dod` (below).
selftest nipr_guard scripts/nipr_guard.py -- python3 scripts/nipr_guard.py --test
# The fleet guard (header block, pure ASCII, NIPR patterns, PS 5.1 parse, lessons; the Administrator, 2026-12-07).
selftest fleet_guard scripts/fleet_guard_test.py -- python3 scripts/fleet_guard_test.py
# The pull-request guard (size cap, acceptance criteria): reusable-pr-guard.yml runs it; here its self-test.
selftest pr_guard scripts/pr_guard.py -- python3 scripts/pr_guard.py --test
# The paste lane (tests/paste_lane.py, kit only): its rule checks everywhere; its paste runs only where Windows PowerShell is.
selftest paste_lane tests/paste_lane.py -- python3 tests/paste_lane.py --test
# A project's own extension files (the kit has none): each proves itself when it has a self-test. The deps are the
# file, its sibling files (for example its test cases: scripts/check_content_local_test.py) and the kit files it extends.
# extension NAME FILE [KIT FILES IT EXTENDS...]: run "python3 FILE --test" when its code names "--test" (not only a comment); else a SKIP line
extension() {
  local name="$1" file="$2"; shift 2
  [ -f "$file" ] || return 0
  if grep -Eq -- "^[^#]*[\"']--test[\"']" "$file"; then selftest "$name" "$file" "${file%.py}"*.py "$@" -- python3 "$file" --test
  else skip "$name self-test" "$file has no self-test (a file that names --test is run with it)"; fi
}
extension check_content_local scripts/check_content_local.py scripts/check_content_scan.py
extension code_standard_gate scripts/code_standard_gate.py scripts/code_standard.py scripts/check_settings.py
[ -f scripts/check_instructions_test.py ] && selftest check_instructions scripts/check_instructions.py -- python3 scripts/check_instructions.py --test
extension check_instructions_local scripts/check_instructions_local.py scripts/check_instructions.py
selftest skill_use scripts/skill_use.py -- python3 scripts/skill_use.py --test
selftest deliver scripts/deliver.py -- python3 scripts/deliver.py --test
selftest fleet_harvest scripts/fleet_harvest.py -- python3 scripts/fleet_harvest.py --test
selftest check_blocks scripts/check_blocks.py scripts/guard_bypass_corpus.json .claude/settings.json -- python3 scripts/check_blocks.py --test
selftest check_lock scripts/check_lock.py -- python3 scripts/check_lock.py --test
selftest fulcrum_palette scripts/fulcrum_palette.py docs/brand/fulcrum.json docs/brand/fulcrum.css -- python3 scripts/fulcrum_palette.py --test
selftest tile_check scripts/tile_check.py docs/brand/tiles.json -- python3 scripts/tile_check.py --test
selftest readme_script_check scripts/readme_script_check.py -- python3 scripts/readme_script_check.py --test
[ -f scripts/check_round.py ] && selftest check_round scripts/check_round.py -- python3 scripts/check_round.py --test
[ -f scripts/round_ready.py ] && selftest round_ready scripts/round_ready.py scripts/docs_only.sh -- python3 scripts/round_ready.py --test
[ -f scripts/check_tutorial_test.py ] && selftest check_tutorial scripts/check_tutorial.py scripts/check_tutorial_test.py -- python3 scripts/check_tutorial.py --test  # kit only
[ -f scripts/check_tutorial_test.py ] && selftest play_tutorial scripts/play_tutorial.py -- python3 scripts/play_tutorial.py --test  # kit only
[ -f scripts/release_guard.py ] && selftest release_guard scripts/release_guard.py -- python3 scripts/release_guard.py --test
[ -f scripts/release_smoke.py ] && selftest release_smoke scripts/release_smoke.py -- python3 scripts/release_smoke.py --test  # kit only
own_ui_files && selftest usaf_palette scripts/usaf_palette.py scripts/fulcrum_palette.py docs/brand/usaf.json docs/brand/usaf.css -- python3 scripts/usaf_palette.py --test
# The kit's copy of the logo routine (kit only: the mark tools use it).
[ -f scripts/svg_optimize.py ] && selftest svg_optimize scripts/svg_optimize.py -- python3 scripts/svg_optimize.py --test
own_ui_files && [ -f scripts/build_teams_card_test.py ] && selftest build_teams_card scripts/build_teams_card.py scripts/build_teams_card_test.py docs/templates/TEAMS_CARD.md \
  -- python3 scripts/build_teams_card.py --test
# The README art maker (kit only): the self-test, and the kit's own banner, button and marker files (step 5d3).
selftest readme_art scripts/readme_art.py docs/brand/social-cards.json docs/brand/usaf.json -- python3 scripts/readme_art.py --test
[ -f scripts/check_fleet_reuse.py ] && selftest check_fleet_reuse scripts/check_fleet_reuse.py docs/standards/fleet-modules.md \
  -- python3 scripts/check_fleet_reuse.py --test
[ -f scripts/anax_stub.py ] && selftest anax_stub scripts/anax_stub.py -- python3 scripts/anax_stub.py --test
[ -f scripts/anax_warm.py ] && selftest anax_warm scripts/anax_warm.py -- python3 scripts/anax_warm.py --test
[ -f scripts/schima_stub.py ] && selftest schima_stub scripts/schima_stub.py -- python3 scripts/schima_stub.py --test
# A Schima lock with no stub: the kit sync skips scripts/schima_stub.py only where no lock exists, so a lock added later
# needs a sync (plan docs/plans/2026-12-17-sync-skip-unused.md); never a silent skip of the Flow ZIP cache.
if [ -f scripts/schima.lock.json ] && [ ! -f scripts/schima_stub.py ] && [ ! -f kit.config.json ]; then
  run "schima stub" bash -c 'echo "FAIL  scripts/schima.lock.json exists but scripts/schima_stub.py is missing: run the kit sync (cached mode: scripts/check.sh --kit-install)"; exit 1'
fi
[ -f scripts/new_app.py ] && selftest new_app scripts/new_app.py -- python3 scripts/new_app.py --test
[ -f scripts/stage_teams_bundles.py ] && selftest stage_teams_bundles scripts/stage_teams_bundles.py -- python3 scripts/stage_teams_bundles.py --test
selftest build_site scripts/build_site.py -- python3 scripts/build_site.py --test
extension build_site_local scripts/build_site_local.py scripts/build_site.py
selftest first_use_check scripts/first_use_check.py -- python3 scripts/first_use_check.py --test
# Kit only: projects have no sync tools. The drift self-test reads the kit's AGENTS.md and stop_check.py.
selftest drift scripts/drift.py @kit-tree AGENTS.md scripts/stop_check.py -- python3 scripts/drift.py --test
selftest pre-push scripts/git-hooks/pre-push -- scripts/git-hooks/pre-push --test
selftest session_checkin scripts/session_checkin.sh -- bash scripts/session_checkin.sh --test
selftest checkin_clones scripts/checkin_clones.sh -- bash scripts/checkin_clones.sh --test
# Kit only: the self-tests of the kit's own tools.
[ -f scripts/sync_fleet.sh ] && selftest sync_fleet scripts/sync_fleet.sh -- bash scripts/sync_fleet.sh --test
[ -f scripts/marks.py ] && [ -f docs/brand/marks/marks.json ] && selftest marks scripts/marks.py docs/brand/marks/marks.json -- python3 scripts/marks.py --test
[ -f kit.config.json ] && selftest kit_package scripts/kit_package.py -- python3 scripts/kit_package.py --test
[ -f scripts/move_kit_pins.py ] && selftest move_kit_pins scripts/move_kit_pins.py -- python3 scripts/move_kit_pins.py --test
[ -f scripts/social_preview.py ] && selftest social_preview scripts/social_preview.py -- python3 scripts/social_preview.py --test
[ -f evals/grader_selftest.sh ] && selftest grader evals/grader_selftest.sh evals/*.sh evals/*.py -- bash evals/grader_selftest.sh
# --kit-self-test: run the kit-only self-tests below whether or not their files changed (a project has no kit.config.json).
saved_changed="$changed"; [ "$kitself" = 1 ] && changed="*all*"
[ -f kit.config.json ] && selftest kit_config scripts/kit_config.py kit.config.json -- python3 scripts/kit_config.py --test  # kit only
# Kit only: the caller templates pin kit.config.json kit_tag and pass only inputs the pinned workflows define.
[ -f kit.config.json ] && selftest workflow_pins scripts/workflow_pins.py -- python3 scripts/workflow_pins.py --test
changed="$saved_changed"
if [ "$untested" -gt 0 ]; then
  # Not through skip(): the count is this run's own (a shard's share), so the line must not take a round-robin slot.
  if [ "$docs_only" = 1 ]; then
    skips+=("SKIP  $untested self-tests (docs-only change: no code, scripts, settings, or brand files changed; set CHECK_ALL=1 to run all)")
  else
    skips+=("SKIP  $untested self-tests (fast lane: those scripts did not change; the full lane runs them)")
  fi
  skip=$((skip + 1))
fi

# The code standard (docs/code-standard.md), both lanes: it takes about 0.1 s. A repo that has not adopted it skips.
# Adopted: .check.state.json holds the "code_standard" baseline. A repo that still has the old .code-standard.json
# runs the check too: it fails there, so the old limits are not dropped in silence.
# Also adopted: the default branch holds a baseline (a deleted state file must fail the check, not skip it).
# (The state file alone is no baseline: the time baselines and the audit write it too.)
on_main() {  # on_main FILE [TEXT]: the default branch has FILE (and FILE holds TEXT)
  local r t; for r in origin/main origin/master; do  # no pipe: with pipefail, grep -q closes a large file early
    t=$(git show "$r:$1" 2>/dev/null) && grep -q -- "${2:-}" <<<"$t" && return 0
  done; return 1
}
if [ -f scripts/code_standard.py ] && { grep -qs '"code_standard"' .check.state.json || [ -f .code-standard.json ] \
     || on_main .check.state.json '"code_standard"' || on_main .code-standard.json '"debt"'; }; then
  run "code standard" python3 scripts/code_standard.py   # fails on a finding that the merge base does not have
elif [ -f scripts/code_standard.py ]; then
  skip "code standard" "no code standard baseline in .check.state.json: adopt it with python3 scripts/code_standard.py --init (docs/code-standard.md)"
fi

# Python parse and line length (docs/code-standard.md C4, C10): ruff, using ruff.toml
# (inherited from per-SHA kit cache when absent in a consumer repo), with caps from .check. Never a silent pass.
ruff_cfg=""
[ -f ruff.toml ] && ruff_cfg="ruff.toml"
if [ -z "$ruff_cfg" ]; then
  _cdir="$(kit_cache_dir 2>/dev/null || true)"
  [ -n "$_cdir" ] && [ -f "$_cdir/archimedes_kit/ruff.toml" ] && ruff_cfg="$_cdir/archimedes_kit/ruff.toml"
fi
# Run ruff against the repo's Python files using repo or cached lint config.
# One Python process writes the line cap and both file lists (the same functions as code_standard.py --python-files).
python_lint() {
  local cap files=() long=() f rc=0
  cap=$(python3 - "$tmp/lint.all" "$tmp/lint.line" <<'PY'
import sys
sys.path.insert(0, "scripts")
import check_settings
import code_standard
try:
    config, _ = code_standard.load()
except ValueError as err:
    sys.exit("CODE-STANDARD fail: %s" % err)
for path, kind in ((sys.argv[1], "all"), (sys.argv[2], "line")):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(code_standard.python_files(config, kind))
print(check_settings.code_config(".")["caps"].get("max_line_chars") or 0)
PY
) || return 1
  while IFS= read -r -d '' f; do files+=("$f"); done <"$tmp/lint.all"
  while IFS= read -r -d '' f; do long+=("$f"); done <"$tmp/lint.line"
  [ "${#files[@]}" -gt 0 ] || return 0
  if [ "$cap" != 0 ] && [ "${#long[@]}" -gt 0 ]; then
    ruff check -q --config "$ruff_cfg" --select E501 --line-length "$cap" "${long[@]}" || rc=1
  fi
  ruff check -q --config "$ruff_cfg" "${files[@]}" || rc=1
  return $rc
}
if [ -n "$ruff_cfg" ]; then
  if command -v ruff >/dev/null; then run "python lint" python_lint
  else no_tool "python lint" "ruff is missing: pip install ruff==0.17.6"; fi
fi

# The shell lint on the files the code standard covers: a finding of level "error" fails, every other one is a WARN line;
# a shellcheck that stops with another exit code fails. Never a silent pass: a missing shellcheck is a SKIP line.
# The fast lane checks only the shell files that changed (S8, plan 2026-12-05); the full lane checks them all.
shell_lint() {
  local files=() f out rc
  python3 scripts/code_standard.py --shell-files >"$tmp/shell.all" || return 1
  while IFS= read -r -d '' f; do
    if [ "$lane" = fast ] && [ "$changed" != "*all*" ]; then
      case "$nl$changed$nl" in *"$nl$f$nl"*) ;; *) continue ;; esac
    fi
    files+=("$f")
  done <"$tmp/shell.all"
  [ "${#files[@]}" -gt 0 ] || return 0
  out="$(shellcheck -f gcc -- "${files[@]}" 2>&1)"; rc=$?
  [ "$rc" -le 1 ] || { echo "FAIL  shellcheck stopped with exit code $rc"; printf '%s\n' "$out"; return 1; }
  [ -z "$out" ] || sed -E '/^[^ ]+:[0-9]+:[0-9]+: error: /{s/^/FAIL  /;b
}
s/^/WARN  /; s/$/; a warning only (shellcheck, docs\/code-standard.md)/' <<<"$out"
  ! grep -qE '^[^ ]+:[0-9]+:[0-9]+: error: ' <<<"$out"
}
# Every tracked shell file parses (bash -n), both lanes: no tool to install, so never a SKIP.
shell_syntax() {
  local f bad=0
  while IFS= read -r -d '' f; do
    [ ! -f "$f" ] || bash -n -- "$f" || { echo "FAIL  $f does not parse (bash -n)"; bad=1; }
  done < <(git ls-files -z -- '*.sh' 'scripts/git-hooks/*')
  return "$bad"
}
run "shell syntax" shell_syntax
if [ -f scripts/code_standard.py ]; then
  if command -v shellcheck >/dev/null; then run "shellcheck" shell_lint
  else no_tool "shellcheck" "shellcheck is missing: pip install shellcheck-py==0.9.0.6"; fi
fi
# Full lane only: bandit (medium severity and higher) on the tracked Python files outside tests/, and gitleaks on the working tree.
# These are the scans of .github/workflows/security.yml, which skips pull requests in a private repo. Never a silent pass: a missing tool is a
# SKIP line that names the install, and red in GitHub Actions (no_tool).
# bandit_tracked: scripts/ with the kit scripts in it, and each other tracked Python file outside tests/ (engine/, tools/, a package).
bandit_tracked() {
  local files=() f
  while IFS= read -r -d '' f; do [ -f "$f" ] && files+=("$f"); done < <(git ls-files -z -- '*.py' ':!tests/' ':!scripts/')
  bandit -q -ll -r scripts/ "${files[@]}"
}
# gitleaks reads a copy of the tracked files (uncommitted edits included): the files of the CI checkout, as gitleaks
# does not skip ignored files (a self-test's __pycache__ is a false finding; the Administrator, 2026-11-25).
gitleaks_tracked() {
  mkdir "$tmp/gitleaks" && git ls-files -z | tar --null --ignore-failed-read -T - -cf - 2>/dev/null | tar -xf - -C "$tmp/gitleaks" &&
    (cd "$tmp/gitleaks" && gitleaks detect --no-git --source . --redact)  # relative paths: a project's path allowlist matches
}
if [ "$lane" = full ] && [ -d scripts ]; then
  # CHECK_BANDIT_BY_WORKFLOW=1 inside GitHub Actions: the local-checks workflow runs bandit itself, hash-pinned, in its own
  # step after this one (reusable-local-checks.yml "Bandit"), so this copy is skipped there: one bandit run per job (fleet
  # audit 2026-12-14, item 3). Outside Actions (a shell, a hook) the flag does nothing.
  if [ "${CHECK_BANDIT_BY_WORKFLOW:-}" = 1 ] && [ "${GITHUB_ACTIONS:-}" = true ]; then
    skip "bandit" "the workflow step Bandit runs it (CHECK_BANDIT_BY_WORKFLOW=1)"
  elif [ "${CHECK_BANDIT_BY_WORKFLOW:-}" = docs-only ] && [ "${GITHUB_ACTIONS:-}" = true ]; then
    skip "bandit" "docs-only change: no Python file changed"
  elif command -v bandit >/dev/null; then run "bandit" bandit_tracked
  else no_tool "bandit" "bandit is missing: pip install bandit==1.9.4"; fi
  if [ "${CHECK_GITLEAKS_BY_WORKFLOW:-}" = 1 ] && [ "${GITHUB_ACTIONS:-}" = true ]; then
    skip "gitleaks" "the workflow step Gitleaks runs it (CHECK_GITLEAKS_BY_WORKFLOW=1)"
  elif command -v gitleaks >/dev/null; then run "gitleaks" gitleaks_tracked
  else no_tool "gitleaks" "gitleaks is missing: go install github.com/zricethezav/gitleaks/v8@v8.30.1"; fi
fi

# skills well-formed: every .claude/skills/*/SKILL.md starts with --- YAML frontmatter, has name: matching the folder, and has a non-empty description:
# The script goes in as -c, not on stdin: start() runs each step as a background job, and a background job reads
# /dev/null, so "python3 -" got an empty script (a silent PASS on Linux; a hung REPL on Windows Python 3.13).
run "skills well-formed" python3 -c "$(cat <<'PY'
import re, sys
from pathlib import Path
ok = True
for skill_md in sorted(Path(".claude/skills").glob("*/SKILL.md")):
    folder = skill_md.parent.name
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        print(f"FAIL skills/{folder}/SKILL.md: does not start with --- frontmatter"); ok = False; continue
    end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"), None)
    if end is None:
        print(f"FAIL skills/{folder}/SKILL.md: no closing --- in frontmatter"); ok = False; continue
    front = "\n".join(lines[1:end])
    nm = re.search(r"(?m)^name:\s*(.+)$", front)
    desc = re.search(r"(?m)^description:\s*(.+)$", front)
    if not nm or nm.group(1).strip() != folder:
        print(f"FAIL skills/{folder}/SKILL.md: name: '{nm.group(1).strip() if nm else ''}' does not match folder '{folder}'"); ok = False
    if not desc or not desc.group(1).strip():
        print(f"FAIL skills/{folder}/SKILL.md: description: is missing or empty"); ok = False
if ok:
    print("SKILLS PASS")
sys.exit(0 if ok else 1)
PY
)"
# The git-safety and key-file deny rules (scripts/check_blocks.py) are all in .claude/settings.json.
[ -f scripts/check_blocks.py ] && [ -f .claude/settings.json ] && run "deny rules" python3 scripts/check_blocks.py --settings
# The kit files of a project are as the last sync wrote them (scripts/check_lock.py; the kit itself has no lock).
[ -f .check.lock ] && { [ -f scripts/check_lock.py ] || grep -q '"scripts/check_lock.py"' .check.lock; } && run "kit lock" python3 scripts/check_lock.py --verify
# Package mode (scripts/kit_package.py, plan 2026-11-23 P3): .check.lock lists a script that git does not track, so the
# installed kit package must be at the lock commit and each such file must equal its copy (pkg_mode, above: from the lock
# alone, because with the package missing the untracked scripts are missing too, and their steps above skip).
kit_package() {
  kit --verify && return 0
  echo "install: scripts/check.sh --kit-install (pip installs the kit package at the commit in .check.lock)"
  return 1
}
pkg_mode && run "kit package" kit_package
# The site page says what the README says (scripts/build_site.py), when README.md has site sections.
[ -f scripts/build_site.py ] && grep -qs -- '<!-- site:' README.md && run "site from README" python3 scripts/build_site.py --check
# The app pages and the UI checks come from the Anax engine (plan 2026-12-10 Phase 2c; engine-v86 locks them): the
# page assembler checks that each app/*.html and engine/admin/*.html matches its manifest, partials and the shell; the UI
# checks are check_app_ui.py (App UI Standard v2.0, UI-11 to UI-13 included), check_app_playwright.py (Chromium matrix and
# long-text stress) and check_app_layout.py (<anax>/docs/standards/app-layout-rules.md). An app runs the copies its
# scripts/anax.lock.json names, through scripts/anax_stub.py; the engine repo (Anax) runs its own copies. Both steps are
# hard: a stale page, a UI finding, a fetch error and a lock that does not list the files all fail. A repo with app pages
# and no way to run them fails too. Locally the page checks print SKIP when Playwright or Chromium is missing
# (--allow-missing); the CI Playwright step runs them without it.
# A machine with a pre-installed Chromium for Playwright (/opt/pw-browsers, as in a Claude cloud session) runs the browser
# checks with it, instead of a SKIP or a failed browser start (plan docs/plans/2026-12-16-docs-only-ci.md, fix 5).
if [ -z "${PLAYWRIGHT_BROWSERS_PATH:-}" ] && [ -d /opt/pw-browsers ]; then export PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers; fi
if [ -f engine/app_html.py ] && [ -f tools/check_app_ui.py ]; then  # the engine repo: its own assembler and checks, no lock
  app_html_check() { python3 engine/app_html.py --check; }
  app_ui_checks() {
    local rc=0
    python3 tools/check_app_ui.py || rc=1
    python3 tools/check_app_playwright.py --allow-missing || rc=1
    python3 tools/check_app_layout.py --allow-missing || rc=1
    return "$rc"
  }
elif [ -f scripts/anax_stub.py ]; then
  app_html_check() { python3 scripts/anax_stub.py html --check --app-root .; }
  app_ui_checks() { python3 scripts/anax_stub.py ui --allow-missing --app-root .; }
else
  app_html_check() { echo "FAIL app pages need scripts/anax_stub.py and scripts/anax.lock.json (engine-v86 or later): run the kit sync"; return 1; }
  app_ui_checks() { app_html_check; }
fi
# USAF 1.3.0 token file + app-fulcrum check: docs/brand/usaf.json tokens are valid and no app CSS/HTML references fulcrum.
# Since kit v2.2.0 an app (it has scripts/anax.lock.json; not the kit, not Anax) runs the copies its Anax lock pins (engine-v88
# or later), each checked by SHA-256 (scripts/anax_warm.py --path; plan docs/plans/2026-12-17-ui-move-locked-checks.md); a
# local leftover is never run. The kit and Anax run their own files. A repo with app pages and no lock fails the step.
# locked_run LEFTOVERS -- REL... -- CMD...: run CMD; an argument that is exactly {N} becomes the checked locked path of the
# Nth REL (no pattern substitution: the same on every bash, whatever the path holds)
locked_run() {
  local leftovers="$1" paths p arg; shift 2
  local rels=(); while [ "$1" != "--" ]; do rels+=("$1"); shift; done; shift
  paths="$(python3 scripts/anax_warm.py --app-root . --path "${rels[@]}")" || { echo "$paths"; return 3; }  # 3: the tool did not start, so this is never soft
  # Every CR goes: Python on Windows ends a line with CR LF, and a here-string can add one more. Then each path must be a file.
  local got=(); while IFS= read -r p; do got+=("$p"); done < <(tr -d '\r' <<<"$paths")
  [ "${#got[@]}" = "${#rels[@]}" ] || { echo "FAIL  anax_warm.py gave ${#got[@]} paths for ${#rels[@]} files"; return 3; }
  for p in "${got[@]}"; do [ -f "$p" ] || { printf 'FAIL  no such file, so the check did not start: %q\n' "$p"; return 3; }; done
  local args=(); for arg in "$@"; do
    if [[ "$arg" =~ ^\{([0-9]+)\}$ ]]; then args+=("${got[${BASH_REMATCH[1]}-1]}"); else args+=("$arg"); fi
  done
  for p in $leftovers; do [ -e "$p" ] && echo "WARN  $p is a leftover since kit v2.2.0 (the locked Anax copy runs): delete it"; done
  "${args[@]}"
}
no_lock_ui() { echo "FAIL this repo has app pages or a Teams card but no scripts/anax.lock.json: lock Anax engine-v88 or later (python3 scripts/anax_stub.py lock <tag>)"; return 3; }
usaf_files="scripts/usaf_palette.py docs/brand/usaf.json docs/brand/usaf.css"
if own_ui_files; then
  [ -f scripts/usaf_palette.py ] && [ -f docs/brand/usaf.json ] && run "usaf palette" python3 scripts/usaf_palette.py
elif [ -f scripts/anax.lock.json ]; then
  # shellcheck disable=SC2086  # the file lists are plain words
  run "usaf palette" locked_run "$usaf_files" -- $usaf_files -- python3 '{1}' --app-root .
elif has_ui; then
  run "usaf palette" no_lock_ui
fi
if compgen -G 'app/src/*.manifest.json' >/dev/null || compgen -G 'engine/admin/src/*.manifest.json' >/dev/null; then
  run "app html build" app_html_check
fi
if compgen -G 'app/*.html' >/dev/null || compgen -G 'engine/admin/*.html' >/dev/null || [ -f scripts/paste_bundles.json ]; then
  run "app ui checks" app_ui_checks
fi
# The paste manifest against the schema of the Anax engine that the app locks, plus the checks a schema cannot express.
# scripts/anax_stub.py manifest runs the locked scripts/check_manifest.py. It fetches the file when the cache is cold.
# A failed fetch fails the step. It needs jsonschema: CI installs scripts/manifest-requirements.txt, so a missing package fails there.
if [ -f scripts/anax_stub.py ] && [ -f scripts/anax.lock.json ] && [ -f scripts/paste_bundles.json ]; then
  if [ "${GITHUB_ACTIONS:-}" != true ] && ! python3 -c 'import jsonschema' 2>/dev/null; then
    skip "app manifest" "jsonschema is missing: pip install --require-hashes -r scripts/manifest-requirements.txt"
  else
    run "app manifest" python3 scripts/anax_stub.py manifest --app-root .
  fi
fi
# Fleet-first module reuse check (AGENTS.md Default 2, FR-1..FR-5).
[ -f scripts/check_fleet_reuse.py ] && run "fleet reuse" python3 scripts/check_fleet_reuse.py
# Microsoft Teams Start Here card check (Standard Q4): runs when docs/TEAMS_CARD.md exists.
# Since kit v2.2.0 an app runs the locked copy of the script and its template (see "usaf palette" above).
card_files="scripts/build_teams_card.py docs/templates/TEAMS_CARD.md"
if [ -f docs/TEAMS_CARD.md ]; then
  if own_ui_files; then
    [ -f scripts/build_teams_card.py ] && run "teams card" python3 scripts/build_teams_card.py --repo-root . --output docs/TEAMS_CARD.md --check
  elif [ -f scripts/anax.lock.json ]; then
    # shellcheck disable=SC2086
    run "teams card" locked_run "$card_files" -- $card_files -- python3 '{1}' --repo-root . --output docs/TEAMS_CARD.md --check
  else
    run "teams card" no_lock_ui
  fi
fi
# The app tiles are the kit's current ones (scripts/tile_check.py; docs/brand/tiles.json). Since kit v2.2.0 an app checks
# against the tiles.json its Anax lock pins; tile_check.py stays a synced kit file (hashed by .check.lock).
if own_ui_files; then
  [ -f scripts/tile_check.py ] && [ -f docs/brand/tiles.json ] && run "app tiles" python3 scripts/tile_check.py
elif [ -f scripts/anax.lock.json ] && [ -f scripts/tile_check.py ]; then
  run "app tiles" locked_run docs/brand/tiles.json -- docs/brand/tiles.json -- python3 scripts/tile_check.py --tiles '{1}'
elif has_ui; then
  run "app tiles" no_lock_ui
fi
# Each generated mark is what scripts/marks.py writes from its master, so the next --write changes nothing (the kit holds the masters).
[ -f scripts/marks.py ] && [ -f docs/brand/marks/marks.json ] && run "generated marks" python3 scripts/marks.py --check
# The README art of the kit has the words of docs/brand/social-cards.json and only USAF colours. With fontTools and Inter, the check
# also compares the letter shapes.
[ -f scripts/readme_art.py ] && [ -d docs/assets/readme ] && run "readme art" python3 scripts/readme_art.py --repo-root . --check
# The README links each gov paste script as one raw .txt link (scripts/readme_script_check.py), where .check has `readme-scripts: <N>`.
[ -f scripts/readme_script_check.py ] && grep -Eq '^[[:space:]]*readme-scripts[[:space:]]*:' .check 2>/dev/null \
  && run "readme scripts" python3 scripts/readme_script_check.py
# The round gate (scripts/check_round.py; .claude/skills/round/SKILL.md "Round standard"), where go.md exists.
# It runs when go.md (also deleted), docs/ROUND*.md or rounds/ changed against origin/main. The round PROJECT.md
# or a round source counts only when go.md has a size line. check_round.py --changed decides; an unknown base: it runs.
# Its own diff, not `touched`:
# `touched` is true on every full run, and a go.md written before the standard must not fail at a kit sync.
if [ -f scripts/check_round.py ] && { [ -f go.md ] || git cat-file -e origin/main:go.md 2>/dev/null; }; then
  if diff_from_base >"$tmp/round-changed"; then
    run "round" python3 scripts/check_round.py --changed "$tmp/round-changed"
  else
    run "round" python3 scripts/check_round.py
  fi
fi
# The tutorial says what the app does (docs/tutorials.md): each changed feature needs an answer, and each step runs in a browser.
if [ -f scripts/check_tutorial.py ] && { [ -d app/src ] || [ -d engine/admin/src ]; }; then
  run "tutorial" python3 scripts/check_tutorial.py
  [ -f scripts/play_tutorial.py ] && run "tutorial play" python3 scripts/play_tutorial.py --allow-missing
fi
# Only a release changes KIT_VERSION or docs/CHANGELOG.md (scripts/release_guard.py), in the kit (docs/changes/ exists).
[ -f scripts/release_guard.py ] && [ -d docs/changes ] && run "release guard" python3 scripts/release_guard.py
# App workflow pins (trace row F37, 26-12-08): each caller workflow of a project pins the minor kit tag of the version its
# .check.lock says it has synced (v<major>.<minor>; the Administrator, 2026-12-10: apps pin @vX.Y, vX.Y.Z is the tested record).
# A project still on an older tag runs old workflow code: the sync PR must move the pins too.
# The kit itself (kit.config.json) is checked by scripts/workflow_pins.py.
[ ! -f kit.config.json ] && [ -f .check.lock ] && [ -d .github/workflows ] && run "kit workflow pins" python3 -c '
import json, pathlib, re, sys
ver = json.loads(pathlib.Path(".check.lock").read_text(encoding="utf-8")).get("version", "")
want = "v" + ".".join(ver.split(".")[:2]) if ver else ""
bad = []
for f in sorted(pathlib.Path(".github/workflows").glob("*.y*ml")):
    for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        m = re.search(r"uses:\s*[\x27\"]?rhope-ops/archimedes_lever/\.github/workflows/[^\s\x27\"]+@([^\s\x27\"#]+)", line)
        if m and ver and m.group(1) != want:
            bad.append(f"{f}:{n}: pins @{m.group(1)}, the synced kit is v{ver}: pin @{want}")
    # draft_fast (plan docs/plans/2026-12-17-ci-load.md K5): a draft runs only light checks, so marking it ready must start
    # a full run: the caller lists ready_for_review in its pull_request types.
    text = f.read_text(encoding="utf-8")
    code = [x.split("#")[0].rstrip() for x in text.splitlines()]
    on = any(re.search(r"draft_fast\s*:\s*(?![\x27\"]?false[\x27\"]?\s*[,}]?\s*$)\S", x, re.I) for x in code)
    pr, ind, ready = False, 0, False
    for x in code:
        m = re.match(r"(\s*)pull_request:\s*$", x)
        if m:
            pr, ind = True, len(m.group(1))
            continue
        if pr and x.strip() and len(x) - len(x.lstrip()) <= ind:
            pr = False
        if pr and re.search(r"(types:.*|^\s*-\s*)\bready_for_review\b", x):
            ready = True
    if on and not ready:
        bad.append(f"{f}: passes draft_fast but its pull_request types lack ready_for_review")
if bad:
    print("FAIL  kit workflow pins: " + "; ".join(bad))
    sys.exit(1)
print(f"kit workflow pins: every caller pins {want}" if ver else "kit workflow pins: no version in .check.lock (skipped)")
'

if [ ! -f scripts/log_check.py ]; then
  :  # starter tier: no project log
elif [ -f docs/LOG.md ] && [ -f scripts/check_blocks.py ] \
  && ! python3 scripts/check_blocks.py --placeholders AGENTS.md >/dev/null \
  && ! python3 scripts/check_blocks.py --placeholders docs/LOG.md >/dev/null; then
  skip "project log" "template placeholders: run first use"
elif [ -f docs/LOG.md ]; then
  run "project log" python3 scripts/log_check.py docs/LOG.md
else
  skip "project log" "no docs/LOG.md: the log lives in the place AGENTS.md Project rules names"
fi
# T6 (plan 2026-11-23): a DECISIONS row By the Administrator quotes the approval. The kit (no .check.lock) always runs it: with no
# approval-quote-exempt-from marker every row is checked. A project runs it where docs/DECISIONS.md has the marker (its sync adds
# it) and prints a SKIP line otherwise. T7: each plan coverage list is complete.
if [ -f scripts/log_check.py ]; then
  if [ ! -f .check.lock ] || grep -qs 'approval-quote-exempt-from' docs/DECISIONS.md; then
    run "decisions approval quote" python3 scripts/log_check.py --decisions
  else
    skip "decisions approval quote" "docs/DECISIONS.md has no approval-quote-exempt-from marker (a sync adds it)"
  fi
  for f in docs/reviews/*-coverage.md; do
    [ -f "$f" ] && run "plan coverage ${f##*/}" python3 scripts/log_check.py --coverage "$f"
  done
fi

# The NIPR guard scan (DEC-NIPR), both lanes, where .check has `nipr-safe: on` or `dod-security: on` (also
# through `preset: dod`). The Python readers are the one home of the .check settings; a .check they cannot read runs
# the guard (fail closed).
nipr_on() {
  [ -f .check ] || return 1
  python3 - <<'PY'
import sys
sys.path.insert(0, "scripts")
try:
    from check_settings import dod_security, nipr_safe
    on = nipr_safe(".") or dod_security(".")
except Exception:  # a misspelt preset or setting: run the guard
    on = True
sys.exit(0 if on else 1)
PY
}
if [ -f scripts/nipr_guard.py ] && nipr_on; then
  run "nipr guard" python3 scripts/nipr_guard.py
fi
# The fleet guard (header, ASCII, PS 5.1 parse, lessons; its NIPR part reads no config) where the NIPR scan is on; it is
# its own step, so the "nipr guard" step above always runs as it did. Elsewhere only its lessons rule runs.
if [ -f scripts/fleet_guard.py ] && nipr_on; then
  run "fleet guard" python3 scripts/fleet_guard.py
elif [ -f scripts/fleet_guard.py ] && [ -f docs/LESSONS_LEARNED.md ]; then
  run "lessons checks" python3 scripts/fleet_guard.py --only lessons
fi

if [ ! -f .check ] && [ ! -f .pii-guard ]; then
  skip "content check" "no .check file: the scan of tracked files is off"
elif [ "${GITHUB_ACTIONS:-}" = "true" ]; then
  # Never a skip here: this job cannot prove that another one ran. The job ps51 also checks the names and the commits.
  [ -n "${PII_GUARD_DENYLIST:-}" ] || echo "NOTE  content check in this job: every check but the names (no name list here). The job ps51 (the kit: content-check) checks the names."
  run "content check" python3 scripts/check_content.py --all --no-names
elif [ "$pii" = 0 ]; then
  skip "content check" "the pre-push hook scans the files and the pushed commits next"
else
  run "content check" python3 scripts/check_content.py --all
fi

# The fleet format (docs/reviews/2026-11-19-fleet-contract.md): both lanes, only where .check has the line `fleet: on`.
if [ -f scripts/fleet_harvest.py ] && grep -Eq '^[[:space:]]*fleet: on[[:space:]]*$' .check 2>/dev/null; then
  run "fleet format" python3 scripts/fleet_harvest.py --check
fi
# Tool versions (plan docs/plans/2026-12-17-ci-load.md K3): both lanes; every pin equals toolchain.json (synced from the kit).
if [ -f toolchain.json ] && [ -f scripts/toolchain_check.py ]; then
  run "toolchain pins" python3 scripts/toolchain_check.py
fi
# Workflow files, both lanes: actionlint, each action at a full commit, no continue-on-error on a guard (scripts/workflow_check.py).
if [ -d .github/workflows ] && [ -f scripts/workflow_check.py ]; then
  run "workflow files" python3 scripts/workflow_check.py
fi
# PS 5.1 types (plan docs/plans/2026-12-17-ci-load.md K8): both lanes; every .ps1/.psm1 and paste .txt that uses a type
# Windows PowerShell 5.1 does not load by itself has the Add-Type for it (scripts/check_ps51_types.py).
if [ -f scripts/check_ps51_types.py ]; then
  run "ps51 types" python3 scripts/check_ps51_types.py
fi
# Built strings (the Administrator, 2026-12-17): a value the content check blocks, built from parts in code, FAILs
# (scripts/check_built_strings.py); both lanes.
if [ -f scripts/check_built_strings.py ]; then
  run "built strings" python3 scripts/check_built_strings.py
fi
# Markdown files, both lanes and docs mode: each link in the repo leads to a file, each new plan has a Status line (scripts/check_docs.py).
if [ -f scripts/check_docs.py ]; then
  run "docs links" python3 scripts/check_docs.py
fi
# The text that people read, both lanes and docs mode: new text is Simple English (scripts/plain_text.py). Old findings are WARN lines.
if [ -f scripts/plain_text.py ]; then
  run "plain text" python3 scripts/plain_text.py
fi
if [ -f kit.config.json ] && [ -f scripts/workflow_pins.py ]; then
  run "workflow pins" python3 scripts/workflow_pins.py
fi

# The steps a person follows (AGENTS.md "Instructions people follow"): both lanes, on the files .check names.
if [ -f scripts/check_instructions.py ]; then
  if grep -Eq '^[[:space:]]*audit-instructions[[:space:]]*:' .check 2>/dev/null; then
    run "instructions" python3 scripts/check_instructions.py
  else
    run "instructions (README.md; no audit-instructions: lines in .check)" python3 scripts/check_instructions.py README.md
  fi
fi

# PnP calls (scripts/Find-PnPCallFault.ps1): with Windows PowerShell 5.1 where it is installed, as in the ps51 job; else a
# quick look with pwsh 7. With neither, nothing read the calls, so the step fails.
if [ -f scripts/Find-PnPCallFault.ps1 ] && [ -n "$(git ls-files '*.ps1' '*.psm1' | grep -vE '(^|/)tests/' | head -n 1)" ]; then
  if command -v powershell.exe >/dev/null 2>&1; then ps=powershell.exe; else ps=pwsh; fi
  if command -v "$ps" >/dev/null 2>&1; then run "pnp calls" "$ps" -NoProfile -NonInteractive -File scripts/Find-PnPCallFault.ps1
  else run "pnp calls" sh -c 'echo "no PowerShell here: install pwsh (PowerShell 7), or run this on Windows with powershell.exe"; exit 1'; fi
fi
# Soft steps (the owner, 2026-12-08, blocker audit docs: fleet-audit/2026-12-08-blocker-audit.md): a step about wording, style,
# size, generated copies or review paperwork warns and never fails the lane. A step that mixes those with a safety finding
# (fleet guard, python lint) is soft only when its output holds no safety finding.
# NIPR, secrets and personal data, git safety, PS 5.1 parse and ASCII, and app tests are not listed here: they stay hard.
soft_fail() {  # soft_fail NAME OUTFILE RC: 0 when the failed step may only warn
  local name="$1" out="$2" line="" hard=""
  # Exit 1 with the checker's own result line is a finding. All else means that the tool did not do its work.
  # Examples: another exit code, a syntax error, a missing file, no output.
  # The exit codes: 2 = python cannot open the script; 3 = locked_run; 126 and 127 = no such command.
  [ "$3" = 1 ] || return 1
  grep -qE '^TIMEOUT: .* \(CHECK_DEADLINE\)|^Traceback \(most recent call last\)' "$out" 2>/dev/null && return 1
  case "$name" in
    "instructions"*) line='^INSTRUCTIONS FAIL: [1-9][0-9]* findings' ;;
    "skills well-formed") line='^FAIL skills/[^ ]*/SKILL\.md: ' ;;
    "site from README") line='^SITE FAIL' ;;
    "teams card") line='^TEAMS CARD FAIL: .* is out of date' ;;
    "usaf palette") line='^USAF FAIL '; hard='^USAF FAIL --app-root ' ;;   # no folder to scan: the check did not start
    "app tiles") line='^TILES FAIL: [1-9][0-9]* finding' ;;
    "generated marks") line='^MARKS CHECK FAIL: stale' ;;
    "readme scripts") line='^README SCRIPTS FAIL: [1-9][0-9]* findings' ;;
    "release guard") line='^RELEASE GUARD FAIL: [1-9][0-9]* findings' ;;
    "project log"|"decisions approval quote"|"plan coverage"*) line='^LOG CHECK FAIL: [1-9][0-9]* finding' ;;
    "fleet reuse") line='^FLEET REUSE FAIL: [1-9][0-9]* finding'; hard='\[FR-2\]' ;;   # FR-2: a second copy of an engine part
    "fleet guard") line='^FLEET GUARD FAIL \([1-9][0-9]* findings\)'; hard='NIPR|FG-(HEADER|ASCII|PARSE)|SyntaxError|Error:' ;;
    "python lint")  # soft when each finding is a long line (E501). A count, no grep -q: with pipefail an early end reads as "none"
      [ "$(grep -vE '(^|: )E501 ' "$out" | grep -cE '(^|: )[A-Z]+[0-9]+ |invalid-syntax|SyntaxError')" = 0 ] || return 1
      line='(^|: )E501 ' ;;
    *) return 1 ;;
  esac
  grep -qE "$line" "$out" 2>/dev/null || return 1
  [ -z "$hard" ] || ! grep -Eq "$hard" "$out"
}
# The kit's own step list (tests/check_steps.txt, kit only): a step that starts here only when its script exists would go
# away with the script. So mine() notes every step that the list expects in the kit, in each lane and shard. Every noted
# step is in the list, with its hard or soft mark. scripts/check_sh_test.sh compares the marks with soft_fail.
step_list() {
  local list=tests/check_steps.txt mark scope name bad=0
  [ -s "$list" ] || { echo "FAIL  $list is missing or empty"; return 1; }
  while read -r mark scope name; do
    case "$mark" in ''|'#'*) continue ;; esac
    case "$scope" in kit) ;; kit-full) [ "$lane" = full ] || continue ;; *) continue ;; esac
    grep -qxF -- "$name" <<<"$seen" || { echo "FAIL  the step \"$name\" did not start and has no SKIP line: its script or its line in scripts/check.sh is gone"; bad=1; }
  done <"$list"
  while IFS= read -r name; do
    [ -z "$name" ] || awk -v n="$name" '!/^#/ { l = $0; sub(/^[^ ]+ +[^ ]+ +/, "", l); if (l == n) f = 1 } END { exit !f }' "$list" \
      || { echo "FAIL  the step \"$name\" is not in $list: add it with its mark (hard, soft or mixed)"; bad=1; }
  done <<<"$seen"
  return "$bad"
}
[ -f kit.config.json ] && run "step list" step_list

wait_below 1  # all steps done, or the deadline
wait 2>/dev/null || true
# inner_skips FILE: how many parts a passed step left out: its SKIP lines plus each "skipped=N" (unittest) and "N skipped" (pytest).
# A self-test of this script prints lines of other runs inside its own "ok" lines: those do not start with SKIP.
inner_skips() {
  awk '/^SKIP[ :]/ { n++; next }
    /^OK \(.*skipped=[0-9]+/ { sub(/.*skipped=/, ""); n += $0 + 0; next }
    /^=*[ ]*[0-9]+ passed.* [0-9]+ skipped/ { match($0, /[0-9]+ skipped/); n += substr($0, RSTART) + 0 }
    END { print n + 0 }' "$1" 2>/dev/null || echo 0
}
# browser_skips FILE: print the lines that say a browser test was skipped; true only where CI installed the browser
# (CHECK_PLAYWRIGHT_REQUIRED=1, reusable-local-checks.yml) and there is such a line.
browser_skips() {
  [ "${CHECK_PLAYWRIGHT_REQUIRED:-}" = 1 ] && grep -iE '(^SKIP[ :]|\.\.\. skipped ).*(playwright|chromium|browser)' "$1" 2>/dev/null
}
# fail_output FILE [N]: every FAIL line above the last N lines of a failed step (default 25), then a note of how many
# lines it left out, then those N lines. A step that prints many lines after its first FAIL no longer hides it
# (fleet audit 2026-12-14, item 8). A hard FAIL shows its last 200 lines, so the cause of a failure that comes and
# goes stays in the CI log (anax #425/#426); a soft WARN and a PASS stay short.
# awk counts a last line with no newline (wc -l does not); -a keeps FAIL lines visible when the output has a NUL byte.
fail_output() {
  local lines keep="${2:-25}"
  [ -f "$1" ] || return 0
  lines=$(awk 'END { print NR }' "$1")
  if [ "$lines" -gt "$keep" ]; then
    head -n $((lines - keep)) "$1" | grep -aE '^[[:space:]]*FAIL'
    echo "... $((lines - keep)) earlier lines not shown (FAIL lines above are kept)"
  fi
  tail -n "$keep" "$1" | awk 1  # awk 1 ends a last line that has no newline, so the next summary line starts on its own line
}
times="" items=() warn=0 warned="" skipped_in=""
for ((i = 1; i <= n; i++)); do
  rc=1 us=0
  [ -f "$tmp/$i.rc" ] && read -r rc us <"$tmp/$i.rc"
  case "$rc" in ''|*[!0-9]*) rc=1 ;; esac; case "$us" in ''|*[!0-9]*) us=0 ;; esac  # an empty or odd .rc file is a failure
  if [ "$rc" = 0 ] && [ "${names[i]}" = "app ui checks" ] && grep -q '^SKIP ' "$tmp/$i.out" 2>/dev/null; then
    # A browser check did not run (--allow-missing): a SKIP line, never PASS (the Administrator, 2026-12-12: "1yes").
    echo "SKIP  ${names[i]} (a browser check did not run; CI runs it)"; skip=$((skip + 1))
    grep -E '^(SKIP|WARN) ' "$tmp/$i.out" | sed 's/^/      /'
  elif [ "$rc" = 0 ] && [ "${names[i]}" = "round" ] && grep -q '^SKIP round' "$tmp/$i.out" 2>/dev/null; then
    # check_round.py --changed found no round change: a SKIP line, never PASS (hard rule 9).
    echo "SKIP  round (go.md, docs/ROUND*.md, rounds/, the round PROJECT.md and the round sources did not change)"; skip=$((skip + 1))
  elif [ "$rc" = 0 ]; then
    if browser_skips "$tmp/$i.out" >"$tmp/browser"; then
      echo "FAIL  ${names[i]} (a browser test was skipped, and this run has CHECK_PLAYWRIGHT_REQUIRED=1)"
      sed 's/^/      /' "$tmp/browser"; fail=$((fail + 1))
    else
      echo "PASS  ${names[i]}"; pass=$((pass + 1))
    fi
    grep -E '^(WARN |SKIP[ :])' "$tmp/$i.out" 2>/dev/null | sed 's/^/      /'  # a passing check can still warn or leave a part out
    inner="$(inner_skips "$tmp/$i.out")"
    [ "$inner" = 0 ] || skipped_in+="${skipped_in:+, }${names[i]} ($inner)"
  elif soft_fail "${names[i]}" "$tmp/$i.out" "$rc"; then
    echo "WARN  ${names[i]} (soft: a wording, style, size or paperwork finding; it never fails the lane)"
    fail_output "$tmp/$i.out" | sed 's/^/      /'; warn=$((warn + 1)); warned+="${warned:+, }${names[i]}"
  else
    echo "FAIL  ${names[i]}"; fail_output "$tmp/$i.out" 200 | sed 's/^/      /'; fail=$((fail + 1))
  fi
  times+="$us ${names[i]}"$'\n'
  items+=("check:${names[i]}=$(secs "$us")")
done
[ "${#skips[@]}" -gt 0 ] && printf '%s\n' "${skips[@]}"

slow="$(printf '%s' "$times" | sort -rn | head -n 3 | while read -r us name; do printf '%s %s s, ' "$name" "$(secs "$us")"; done)"
wall=$(( $(now) - t0 ))
lanename="$lane lane"; [ "$shard_n" = 0 ] || lanename="$lane lane shard $shard_i/$shard_n"
timeline="TIME  $lanename $(secs "$wall") s wall; slowest: ${slow%, }"
echo "$timeline"
# The lane total only for a run of every step (a shard's wall time is not the lane's).
[ "$lane" = full ] && [ "$docs_only" = 0 ] && [ "$shard_n" = 0 ] && items=("check=$(secs "$wall")" ${items[@]+"${items[@]}"})
echo "$timeline ($(date '+%Y-%m-%d %H:%M'), ${head:0:7})" >"$gitdir/check-last" 2>/dev/null || true

total=$((pass + warn + fail + skip))
[ -z "$warned" ] || echo "WARNED: $warned"
[ -z "$skipped_in" ] || echo "SKIPPED INSIDE A PASSED STEP: $skipped_in"
if [ "$fail" -eq 0 ]; then
  # The stamp says "every check of this lane passed here": not written when the caller scans personal data itself,
  # nor by a shard (it ran only its share of the steps).
  if [ "$pii" = 1 ] && [ "$shard_n" = 0 ] && [ "$head" = "$(git rev-parse HEAD 2>/dev/null)" ] && clean; then
    s_name="$lane"; [ "$docs_only" = 1 ] && s_name=docs  # a docs-only run is not a full test run
    echo "$s_name $head" >"$stamp"
    # The receipt names the tree, not the commit: scripts/deliver.py merge refuses a pull request whose head tree differs.
    echo "$(git rev-parse 'HEAD^{tree}' 2>/dev/null) $s_name PASS" >"$gitdir/check-receipt"
  fi
  echo "CHECK PASS: $pass passed, $warn warned, $skip skipped, of $total"
else
  rm -f "$stamp" "$gitdir/check-receipt"
  echo "CHECK FAIL: $fail failed, $pass passed, $warn warned, $skip skipped, of $total"
  exit 1
fi
