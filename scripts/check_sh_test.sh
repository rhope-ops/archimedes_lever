#!/usr/bin/env bash
# The self-test of scripts/check.sh (moved out of check.sh in kit 16.0.0: plan 1.1). Each case runs check.sh in a
# small temporary repo: a fake kit script with a --test, and a check.local.sh that records its argument.
# Usage: bash scripts/check_sh_test.sh   (or: scripts/check.sh --test). Prints ok/FAIL lines and CHECK SELF-TEST PASS|FAIL.
# Prevents: a change to check.sh that breaks a lane, the stamp, the SKIP lines, the shards or the package mode without a
# failing test
# The cases are in independent groups; each group has its own temporary repo, and the groups run in parallel (at most
# the core count at once; one at a time where bash has no "wait -n"). The fake programs are made once and shared.
# Network: none. Writes: temporary folders only. Credentials: none.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd -P)"
self="$here/check.sh"
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_PREFIX GIT_COMMON_DIR GIT_IMPLICIT_WORK_TREE
# Each case runs this script in a small temporary repo: a fake kit script with a --test, and a check.local.sh that
# records its argument. CHECK_IN_TEST stops the inner runs from starting this self-test again.
# A failed mktemp must stop here: with an empty $base the cases below would write at the top of the file system.
if ! base="$(mktemp -d)" || [ ! -d "$base" ]; then echo "CHECK SELF-TEST FAIL: no temporary folder"; exit 1; fi
trap 'rm -rf "$base"' EXIT
export CHECK_IN_TEST=1
export CHECK_NO_AUTO_KIT=1  # no automatic --kit-install (no pip call) in the inner runs; the fresh-clone cases unset it
unset CHECK_ALL CHECK_SHARD CHECK_BANDIT_BY_WORKFLOW CHECK_PS_BY_PS51 CHECK_PS51_SUITES  # a forced full run, a CI shard or the workflow's bandit flag must not
# change the cases below
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1  # the host's git config (signing, templates) must not matter
unset GIT_CONFIG_PARAMETERS GIT_CONFIG_COUNT  # nor "git -c ..." on the command that started this run

# ---- Shared fake programs (made once) ----
s="$base/shared"; mkdir -p "$s"
# The PATH of a lint case puts, in place of each folder that holds ruff, shellcheck, bandit or gitleaks, a folder of links
# to its other programs (a runner can have shellcheck in /usr/bin, next to bash and git).
nolint=""; i=0
while IFS= read -r d; do
  if [ -x "$d/ruff" ] || [ -x "$d/shellcheck" ] || [ -x "$d/bandit" ] || [ -x "$d/gitleaks" ]; then
    i=$((i+1)); mkdir -p "$s/nolint/$i"
    for f in "$d"/*; do case "${f##*/}" in ruff|shellcheck|bandit|gitleaks) ;; *) [ -x "$f" ] && ln -s "$f" "$s/nolint/$i/";; esac; done
    d="$s/nolint/$i"
  fi
  nolint+="${nolint:+:}$d"
done < <(tr ':' '\n' <<<"$PATH")
# A fake mktemp names a folder that does not exist inside $s: if the stop ever breaks, the writes fail there, never
# outside this test's folder.
mkdir -p "$s/fakebin"; printf '#!/bin/sh\necho "%s"\n' "$s/missing" > "$s/fakebin/mktemp"; chmod +x "$s/fakebin/mktemp"
# A fake archimedes-kit command that passes.
mkdir -p "$s/pkgbin"; printf '#!/bin/sh\necho "KIT PACKAGE PASS: $*"\n' > "$s/pkgbin/archimedes-kit"; chmod +x "$s/pkgbin/archimedes-kit"
# --kit-install under PEP 668: a fake python3 whose pip refuses the system Python (or fails with $PIPERR).
mkdir -p "$s/pep668"
cat >"$s/pep668/python3" <<EOF
#!/bin/sh
case "\$*" in
*"-m pip install"*) echo "\$*" >>"$s/pip.log"; case "\$*" in *--break-system-packages*) exit 0;; esac
  echo "error: \${PIPERR:-externally-managed-environment}" >&2; exit 1;;
*"-m archimedes_kit.kit_package"*) shift 2; echo "KIT PACKAGE PASS: module \$*"; exit 0;;
esac
exec $(command -v python3) "\$@"
EOF
chmod +x "$s/pep668/python3"
nopkg="$s/nopkg:$(dirname "$(command -v python3)"):$(dirname "$(command -v git)"):/usr/bin:/bin"  # a PATH with no archimedes-kit
nokit="$s/pep668:$(dirname "$(command -v git)"):/usr/bin:/bin"  # no archimedes-kit command

# ---- Helpers (each group sets $t to its own folder) ----
# git in the test repo, with a fixed author and no signing
g() { git -C "$t/r" -c user.email=t@t -c user.name=t -c commit.gpgsign=false "$@"; }
# setup: the test repo of a group
setup() {
  git init -q -b main "$t/r"; echo __pycache__ >> "$t/r/.git/info/exclude"; mkdir -p "$t/r/scripts"
  cp "$self" "$t/r/scripts/check.sh"; cp "$here/check_sh_test.sh" "$here/ps51_suites.py" "$here/check_settings.py" "$here/check_content_scan.py" "$t/r/scripts/"
  # Like the real self-tests, the fake one makes a temporary repo and commits in it.
  cat > "$t/r/scripts/stop_check.py" <<'PY'
import subprocess, tempfile
with tempfile.TemporaryDirectory() as d:
  subprocess.run(["git", "init", "-q", d], check=True)
  subprocess.run(["git", "-C", d, "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false",
                  "commit", "-q", "--allow-empty", "-m", "stray"], check=True)
print("fake self-test")
PY
  printf '%s\n' 'print("fake self-test")' > "$t/r/scripts/log_check.py"
  printf '%s\n' 'import log_check' > "$t/r/scripts/timeline.py"
  # the fake check.local.sh expands its own $1 when it runs
  # shellcheck disable=SC2016
  printf '%s\n' 'echo "arg=${1:-none}" > "$(git rev-parse --git-dir)/local-arg"' \
    'echo "${CHECK_DOCS_ONLY-unset}" > "$(git rev-parse --git-dir)/local-docs"' '[ ! -f fail.flag ]' > "$t/r/scripts/check.local.sh"
  g add -A; g commit -q -m a; g update-ref refs/remotes/origin/main HEAD
}
fails=0
# ok NAME GOT WANT: print ok or FAIL, and remember a failure
ok() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1 (got: $2; want: $3)"; fails=1; fi; }
# run the copied check.sh in the test repo with these arguments; stderr joins stdout
c() { (cd "$t/r" && bash scripts/check.sh "$@" 2>&1); }
# nt ARGS...: run the copied check.sh with the fake mktemp; print its last line and its exit code
nt() { { cd "$t/r" && PATH="$s/fakebin:$PATH" bash scripts/check.sh "$@" 2>&1; echo "rc=$?"; } | tail -n 2; }
# steps: the sorted PASS/FAIL/SKIP step names of the run output on stdin
steps() { sed -En 's/^(PASS|WARN|FAIL|SKIP)  //p' | sort; }

# ---- Groups: each starts from a fresh test repo ----
# Test full and fast lane selection and dependency triggers.
group_lanes() {
  local out
  out="$(c)"; ok "full lane passes" "$?" 0
  ok "full lane runs the self-test of an unchanged script" "$(printf '%s\n' "$out" | grep -c '^PASS  stop_check self-test')" 1
  ok "full lane: check.local.sh gets no argument" "$(cat "$t/r/.git/local-arg")" "arg=none"
  ok "no change: check.local.sh gets CHECK_DOCS_ONLY=0" "$(cat "$t/r/.git/local-docs")" 0
  echo '# code change' >> "$t/r/scripts/log_check.py"; rm -f "$t/r/.git/local-docs"
  CHECK_DOCS_ONLY=1 c >/dev/null
  ok "CHECK_DOCS_ONLY=1 from the environment on a code change: check.local.sh gets 0" "$(cat "$t/r/.git/local-docs")" 0
  g checkout -q -- scripts/log_check.py
  ok "a pass on a clean tree writes the full stamp" "$(cut -d' ' -f1 "$t/r/.git/check-pass")" full
  ok "a pass writes the receipt: tree sha, lane, PASS" "$(cat "$t/r/.git/check-receipt")" "$(g rev-parse 'HEAD^{tree}') full PASS"
  ok "a TIME line names the lane" "$(printf '%s\n' "$out" | grep -c '^TIME  full lane ')" 1
  ok "--cached uses the full stamp" "$(c --cached | head -n 1 | cut -c1-18)" "CHECK PASS (cached"
  ok "--cached --fast uses the full stamp" "$(c --cached --fast | head -n 1 | cut -c1-18)" "CHECK PASS (cached"
  echo x > "$t/r/new.txt"
  ok "a dirty tree is not cached" "$(c --cached | grep -c 'cached')" 0
  ok "a run on a dirty tree writes no new stamp" "$( [ -f "$t/r/.git/check-pass" ] && cut -d' ' -f2 "$t/r/.git/check-pass")" "$(g rev-parse HEAD)"
  g add -A; g commit -q -m b
  ok "a new commit is not cached" "$(c --cached --fast | grep -c 'cached')" 0
  ok "fast lane: check.local.sh gets --fast" "$(cat "$t/r/.git/local-arg")" "arg=--fast"
  ok "fast lane skips the self-test of an unchanged script" "$(c --fast | grep -c 'stop_check self-test')" 0
  ok "a fast stamp does not pass a full run" "$(c --cached | grep -c 'cached')" 0
  echo "# changed" >> "$t/r/scripts/stop_check.py"
  ok "fast lane runs the self-test of a changed script" "$(c --fast | grep -c '^PASS  stop_check self-test')" 1
  ok "fast lane skips timeline while log_check is unchanged" "$(c --fast | grep -c 'timeline self-test')" 0
  echo "# changed" >> "$t/r/scripts/log_check.py"
  ok "a change to log_check also runs the timeline self-test (it imports log_check)" "$(c --fast | grep -c '^PASS  timeline self-test')" 1
}
# The fast lane starts a self-test when a script that it imports changed, also through another script (kit-09).
group_imports() {
  # timeline -> log_check -> deep; the case prints how many timeline and stop_check self-tests start
  starts() { local out; out="$(c --fast)"; echo "$(grep -cE '^(PASS|FAIL)  timeline self-test' <<<"$out") $(grep -cE '^(PASS|FAIL)  stop_check self-test' <<<"$out")"; }
  # base TEXT FILE: commit TEXT as scripts/FILE and make it the state of origin/main
  base() { printf '%b' "$1" > "$t/r/scripts/$2"; g add -A; g commit -q --allow-empty -m "$2"; g update-ref refs/remotes/origin/main HEAD; }
  base 'def f():\n  import deep\n' log_check.py; base '' deep.py
  ok "no change: no self-test starts" "$(starts)" "0 0"
  echo '# changed' >> "$t/r/scripts/deep.py"
  ok "a change starts the self-test of a script that imports it through another one, inside a function" "$(starts)" "1 0"
  rm "$t/r/scripts/deep.py"
  ok "a deleted script starts it too" "$(starts)" "1 0"
  base '' deep.py
  echo '# changed' >> "$t/r/scripts/stop_check.py"
  ok "a script that nothing imports starts only its own self-test" "$(starts)" "0 1"
  base 'print("fake self-test")\n' stop_check.py; base 'def (\n' deep.py; echo x > "$t/r/new.py"
  ok "a needed script that cannot be read: the self-test starts at each change" "$(starts)" "1 0"
  base '' deep.py; base 'print("scripts/timeline.py: scripts/deep.py", end="\\r\\n")\n' check_settings.py; echo '# changed' >> "$t/r/scripts/deep.py"
  ok "a list with Windows line ends is read" "$(starts)" "1 0"
  base '' deep.py; base 'raise SystemExit(1)\n' check_settings.py; echo x > "$t/r/new.py"
  ok "no list: every self-test starts" "$(starts)" "1 1"
}
# Test failure exit codes, bad flags, and check-pass cache invalidation.
group_fail() {
  echo "# changed" >> "$t/r/scripts/stop_check.py"
  g commit -q -am c; rm -f "$t/r/.git/check-pass"
  c --fast --no-content >/dev/null
  ok "--no-content writes no stamp" "$( [ -f "$t/r/.git/check-pass" ] && echo stamp || echo none)" none
  c >/dev/null; touch "$t/r/fail.flag"
  c >/dev/null; ok "a failing check fails the run" "$?" 1
  ok "a failed run removes the stamp" "$( [ -f "$t/r/.git/check-pass" ] && echo stamp || echo none)" none
  ok "a failed run removes the receipt" "$( [ -f "$t/r/.git/check-receipt" ] && echo receipt || echo none)" none
  rm "$t/r/fail.flag"
  # A failed step prints every FAIL line, also one above its last 200 lines, and the last 200 lines.
  cp "$t/r/scripts/check.local.sh" "$t/r/local.bak"
  # shellcheck disable=SC2016
  printf '%s\n' 'echo "FAIL early finding"' 'for i in $(seq 230); do echo "line $i"; done' 'printf "line end"' 'exit 1' > "$t/r/scripts/check.local.sh"
  out="$(c)"
  ok "a failed step shows a FAIL line above its last 200 lines" "$(grep -c '^      FAIL early finding$' <<<"$out")" 1
  ok "a failed step still shows its last line (no newline at its end)" "$(grep -c '^      line end$' <<<"$out")" 1
  ok "a failed step shows no line twice" "$(grep -c '^      line 230$' <<<"$out")" 1
  ok "a failed step shows its last 200 lines, not only 25" "$(grep -c '^      line 100$' <<<"$out")" 1
  ok "a failed step leaves out the lines above its last 200" "$(grep -c '^      line 20$' <<<"$out")" 0
  ok "a failed step says how many lines it left out" "$(grep -c '^      \.\.\. 32 earlier lines not shown' <<<"$out")" 1
  mv "$t/r/local.bak" "$t/r/scripts/check.local.sh"
  g update-ref -d refs/remotes/origin/main
  ok "no default branch ref: the fast lane runs every self-test" "$(c --fast | grep -c '^PASS  stop_check self-test')" 1
  c --bogus >/dev/null 2>&1; ok "an unknown flag exits 2" "$?" 2
  # CHECK_DEADLINE: a step that sleeps 30 s ends the run at the deadline, named as a FAIL; a normal run is unchanged.
  # The stuck step sleeps a value unique to this run, so the leftover-process count sees only this run's sleep.
  local t0 out dur stuck="29.$$"
  ok "a normal run passes with the deadline set" "$(CHECK_DEADLINE=60 c | tail -n 1 | cut -c1-10)" "CHECK PASS"
  # The project checks are the longest step and the deadline counts from the start of the run, so they start before every other step.
  ok "the project checks start first" "$(c | grep -E '^(PASS|WARN|FAIL)  ' | head -n 1)" "PASS  project checks (check.local.sh)"
  printf 'sleep %s\n' "$stuck" > "$t/r/scripts/check.local.sh"
  t0=$SECONDS; out="$(cd "$t/r" && CHECK_DEADLINE=2 bash scripts/check.sh 2>&1; echo "rc=$?")"; dur=$((SECONDS - t0))
  ok "a stuck step: the run exits non-zero" "$(grep -c '^rc=1$' <<<"$out")" 1
  ok "a stuck step: the run ends well before 30 s" "$([ "$dur" -lt 20 ] && echo yes || echo "no ($dur s)")" yes
  ok "a stuck step: FAIL line" "$(grep -c '^FAIL  project checks (check.local.sh)$' <<<"$out")" 1
  ok "a stuck step: TIMEOUT line names it (or not started under load)" "$(grep -c 'TIMEOUT: project checks (check.local.sh) was .*(CHECK_DEADLINE)' <<<"$out")" 1
  ok "a stuck step: CHECK FAIL line" "$(grep -c '^CHECK FAIL' <<<"$out")" 1
  # The stuck step must fail every time: a killed step once wrote its own .rc and the run ended CHECK PASS. Repeat the case.
  local r bad=0
  for r in 1 2 3 4 5; do
    out="$(cd "$t/r" && CHECK_DEADLINE=1 bash scripts/check.sh 2>&1)"
    grep -q '^FAIL  project checks' <<<"$out" && grep -q 'TIMEOUT: project checks' <<<"$out" && grep -q '^CHECK FAIL' <<<"$out" \
      && ! grep -q 'CHECK PASS\|^WARN  project checks' <<<"$out" || bad=$((bad + 1))
  done
  ok "a stuck step fails in each of 5 runs (FAIL, TIMEOUT line, CHECK FAIL, never WARN or PASS)" "$bad" 0
  # the step's child process is stopped too (only where pgrep exists)
  if command -v pgrep >/dev/null 2>&1; then ok "no sleep of the stuck step stays alive" "$(pgrep -fc "sleep $stuck" || true)" 0; fi
  # Under load an earlier serial step can pass the 2 s limit first, so count at least one TIMEOUT line.
  ok "a stuck step with CHECK_SERIAL=1 also ends with a TIMEOUT" "$([ "$(CHECK_SERIAL=1 CHECK_DEADLINE=2 c | grep -c ' TIMEOUT: ')" -ge 1 ] && echo yes || echo no)" yes
}
# Test linter skips, fast-lane shellcheck scoping, and staged-file handling.
group_lint() {
  local out
  g update-ref -d refs/remotes/origin/main
  # The code standard: skipped while nothing holds a baseline; run when the default branch holds one, also a large
  # one (over 64 KB), although the state file of the work tree is gone.
  printf '%s\n' 'print("CODE-STANDARD fake")' > "$t/r/scripts/code_standard.py"
  echo '{"timings": {"check": {"steps": {"code standard": 1}}}}' > "$t/r/.check.state.json"
  g add -A; g commit -q -m "state without a baseline"; g update-ref refs/remotes/origin/main HEAD
  ok "no baseline here or on the default branch: the code standard is skipped" "$(c | grep -c '^SKIP  code standard')" 1
  python3 -c 'import json; print(json.dumps({"code_standard": {"debt": {"length": {"f%d.py::main" % i: 99 for i in range(4000)}}}}, indent=1))' > "$t/r/.check.state.json"
  g add -A; g commit -q -m "a large baseline"; g update-ref refs/remotes/origin/main HEAD
  rm "$t/r/.check.state.json"
  ok "a large baseline on the default branch, state file deleted: the code standard runs" "$(c | grep -c '^PASS  code standard$')" 1
  g checkout -q .check.state.json; g update-ref -d refs/remotes/origin/main
  # The Python lint (ruff): no config file, no step; with it and ruff missing, a SKIP line that names the install, never a silent pass.
  ok "no ruff.toml: no Python lint step" "$(c | grep -c 'python lint')" 0
  touch "$t/r/ruff.toml"
  ok "a missing linter is a SKIP line that names the install" \
    "$(cd "$t/r" && GITHUB_ACTIONS='' PATH="$nolint" bash scripts/check.sh 2>&1 | grep -c '^SKIP  python lint (ruff is missing: pip install ruff==0.17.6)$')" 1
  rm "$t/r/ruff.toml"
  # The shell lint: a missing tool is a SKIP line that names the install; findings are WARN lines and the step passes.
  ok "a missing shellcheck is a SKIP line that names the install" \
    "$(cd "$t/r" && GITHUB_ACTIONS='' PATH="$nolint" bash scripts/check.sh 2>&1 | grep -c '^SKIP  shellcheck (shellcheck is missing: pip install shellcheck-py==0.9.0.6)$')" 1
  # bandit: full lane only; a missing bandit is a SKIP line that names the install.
  ok "a missing bandit is a SKIP line that names the install (full lane)" \
    "$(cd "$t/r" && GITHUB_ACTIONS='' PATH="$nolint" bash scripts/check.sh 2>&1 | grep -c '^SKIP  bandit (bandit is missing: pip install bandit==1.9.4)$')" 1
  ok "CHECK_BANDIT_BY_WORKFLOW=1 in Actions: bandit is a SKIP line that names the workflow step" \
    "$(cd "$t/r" && CHECK_BANDIT_BY_WORKFLOW=1 GITHUB_ACTIONS=true bash scripts/check.sh 2>&1 | grep -c '^SKIP  bandit (the workflow step Bandit runs it (CHECK_BANDIT_BY_WORKFLOW=1))$')" 1
  ok "CHECK_BANDIT_BY_WORKFLOW=docs-only in Actions: the SKIP line says docs-only" \
    "$(cd "$t/r" && CHECK_BANDIT_BY_WORKFLOW=docs-only GITHUB_ACTIONS=true bash scripts/check.sh 2>&1 | grep -c '^SKIP  bandit (docs-only change')" 1
  ok "CHECK_BANDIT_BY_WORKFLOW=1 outside Actions does not skip bandit" \
    "$(cd "$t/r" && CHECK_BANDIT_BY_WORKFLOW=1 GITHUB_ACTIONS= PATH="$nolint" bash scripts/check.sh 2>&1 | grep -c '^SKIP  bandit (bandit is missing: pip install bandit==1.9.4)$')" 1
  ok "CHECK_BANDIT_BY_WORKFLOW other than 1 does not skip bandit" \
    "$(cd "$t/r" && CHECK_BANDIT_BY_WORKFLOW=yes GITHUB_ACTIONS=true PATH="$nolint" bash scripts/check.sh 2>&1 | grep -c '^FAIL  bandit$')" 1
  touch "$t/r/ruff.toml"
  ok "in Actions a missing ruff, shellcheck, bandit or gitleaks is red" \
    "$(cd "$t/r" && GITHUB_ACTIONS=true PATH="$nolint" bash scripts/check.sh 2>&1 | grep -cE '^FAIL  (python lint|shellcheck|bandit|gitleaks)$')" 4
  ok "in Actions a missing tool makes the run red" "$(cd "$t/r" && GITHUB_ACTIONS=true PATH="$nolint" bash scripts/check.sh >/dev/null 2>&1; echo $?)" 1
  ok "in Actions the workflow step can run gitleaks: a SKIP line that names it" \
    "$(cd "$t/r" && CHECK_GITLEAKS_BY_WORKFLOW=1 GITHUB_ACTIONS=true PATH="$nolint" bash scripts/check.sh 2>&1 | grep -c '^SKIP  gitleaks (the workflow step Gitleaks runs it')" 1
  rm "$t/r/ruff.toml"
  # A Schima lock with no stub FAILs (plan 2026-12-17-sync-skip-unused.md): the sync skips the stub only with no lock.
  : > "$t/r/scripts/schima.lock.json"
  ok "a Schima lock with no scripts/schima_stub.py: FAIL that names the sync" \
    "$(cd "$t/r" && bash scripts/check.sh --fast 2>&1 | grep -c 'scripts/schima.lock.json exists but scripts/schima_stub.py is missing: run the kit sync')" 1
  rm -f "$t/r/scripts/schima.lock.json"
  ok "the fast lane runs no bandit" "$(cd "$t/r" && PATH="$nolint" bash scripts/check.sh --fast 2>&1 | grep -c 'bandit')" 0
  ok "a missing gitleaks is a SKIP line that names the install (full lane)" \
    "$(cd "$t/r" && GITHUB_ACTIONS='' PATH="$nolint" bash scripts/check.sh 2>&1 | grep -c '^SKIP  gitleaks (gitleaks is missing: go install github.com/zricethezav/gitleaks/v8@v8.30.1)$')" 1
  ok "the fast lane runs no gitleaks" "$(cd "$t/r" && PATH="$nolint" bash scripts/check.sh --fast 2>&1 | grep -c 'gitleaks')" 0
  if command -v shellcheck >/dev/null; then
    # bad.sh holds an unquoted $1 on purpose: the finding under test
    # shellcheck disable=SC2016
    printf '%s\n' '#!/bin/bash' 'echo $1' > "$t/r/bad.sh"; printf '%s\n' 'import sys' 'sys.stdout.write("bad.sh\0" if "--shell-files" in sys.argv else "")' > "$t/r/scripts/code_standard.py"
    out="$(c)"; ok "a shellcheck finding is a WARN line" "$(printf '%s\n' "$out" | grep -c '^      WARN  bad.sh:2:.*SC2086')" 1
    ok "a finding does not fail the step" "$(printf '%s\n' "$out" | grep -c '^PASS  shellcheck$')" 1
    ok "the run with a finding exits 0" "$(cd "$t/r" && bash scripts/check.sh >/dev/null 2>&1; echo $?)" 0
    # S8: the fast lane lints only the shell files that changed.
    g add bad.sh; g commit -q -m "bad.sh"; g update-ref refs/remotes/origin/main HEAD
    ok "fast lane: an unchanged shell file is not linted" "$(c --fast | grep -c 'WARN  bad.sh:')" 0
    # the same finding on a new line
    # shellcheck disable=SC2016
    echo 'echo $2' >> "$t/r/bad.sh"
    ok "fast lane: a changed shell file is linted" "$(c --fast | grep -c '^      WARN  bad.sh:3:.*SC2086')" 1
    g rm -q -f bad.sh; g commit -q -m "no bad.sh"; g update-ref -d refs/remotes/origin/main
  else echo "SKIP the shellcheck WARN cases: shellcheck is not installed here"; fi
  printf '%s\n' 'print("CODE-STANDARD fake")' > "$t/r/scripts/code_standard.py"
  # A git error is not a clean tree: with a broken index, a stamp for this commit must not be used.
  c >/dev/null; ok "a stamp exists before the index breaks" "$(cut -d' ' -f2 "$t/r/.git/check-pass")" "$(g rev-parse HEAD)"
  cp "$t/r/.git/index" "$t/index.bak"; echo broken > "$t/r/.git/index"
  ok "a git error is not treated as a clean tree" "$(c --cached 2>&1 | grep -c 'cached')" 0
  cp "$t/index.bak" "$t/r/.git/index"
}
# Test GIT_DIR isolation and environment handling inside git hooks.
group_env() {
  local o want
  # Python on Windows ends each line with CR LF: the same lane gives the same result lines, and the kit cache path has no CR.
  local real cr="$t/crbin"; real="$(command -v python3)"; mkdir -p "$cr"
  printf '#!/bin/bash\n"%s" "$@" | perl -pe "s/\\r?\\n/\\r\\n/"\nexit "${PIPESTATUS[0]}"\n' "$real" >"$cr/python3"; chmod +x "$cr/python3"
  ok "the stand-in python3 writes CR LF and keeps the exit code" \
    "$(PATH="$cr:$PATH" python3 -c 'print(1); raise SystemExit(3)' | od -An -c | tr -d ' '):$(PATH="$cr:$PATH" python3 -c 'raise SystemExit(3)'; echo $?)" '1\r\n:3'
  ok "python3 output with CR LF: the same result lines" \
    "$(cd "$t/r" && PATH="$cr:$PATH" bash scripts/check.sh 2>&1 | tr -d '\r' | grep -E '^(PASS|FAIL|WARN|SKIP|CHECK) ')" "$(c | grep -E '^(PASS|FAIL|WARN|SKIP|CHECK) ')"
  { sed -n '/^kit_cache_dir() {/,/^}/p' "$here/check.sh"; echo 'kit_cache_dir | od -An -c | tr -d " \n"'; } >"$t/kcd.sh"; mkdir -p "$t/kcd"
  echo '{"commit": "abc"}' >"$t/kcd/.check.lock"
  ok "python3 output with CR LF: the kit cache folder" "$(cd "$t/kcd" && ARCHIMEDES_KIT_CACHE=/k PATH="$cr:$PATH" bash "$t/kcd.sh")" "/k/abc"
  # Inside a hook git sets GIT_DIR (in a linked worktree it points at the real repo): the self-tests' "git init"
  # and "git commit" must not write into that repo.
  o="$t/other"; git init -q -b main "$o"
  git -C "$o" -c user.email=t@t -c user.name=t -c commit.gpgsign=false commit -q --allow-empty -m base
  want="$(git -C "$o" rev-parse HEAD) $(git -C "$o" rev-list --count HEAD) $(git -C "$o" config --get core.bare)"
  (cd "$t/r" && GIT_DIR="$o/.git" bash scripts/check.sh >/dev/null 2>&1)
  ok "a run with GIT_DIR set leaves that repo unchanged" "$(git -C "$o" rev-parse HEAD) $(git -C "$o" rev-list --count HEAD) $(git -C "$o" config --get core.bare)" "$want"
  mkdir -p "$t/r/sub"
  ok "a run from a subfolder with GIT_DIR set still runs the checks" "$(cd "$t/r/sub" && GIT_DIR="$t/r/.git" bash ../scripts/check.sh 2>&1 | grep -c '^PASS  stop_check self-test')" 1
  # The check-in self-test must not delete the folder it runs in when it cannot make a temporary folder.
  if [ -f "$here/session_checkin.sh" ]; then
    mkdir -p "$t/keep"; cp "$here/session_checkin.sh" "$t/keep/"; touch "$t/keep/marker"
    (cd "$t/keep" && TMPDIR="$t/no-such-dir" bash session_checkin.sh --test >/dev/null 2>&1)
    ok "check-in self-test with no temporary folder: fails, deletes nothing" "$?:$( [ -f "$t/keep/marker" ] && echo kept)" "1:kept"
  fi
  # With no temporary folder, check.sh stops at once (a real run and this self-test).
  ok "a real run with no temporary folder fails at once" "$(nt)" "CHECK FAIL: no temporary folder (mktemp failed)
rc=1"
  ok "the self-test with no temporary folder fails at once" "$(nt --test)" "CHECK SELF-TEST FAIL: no temporary folder
rc=1"
}
# Test cached-kit package mode and project extension self-tests.
group_package() {
  local out
  # A project's own extension files: the self-test of each runs when the file names --test (full lane: always; fast
  # lane: when the file, or a kit file it extends, changed); a file with no self-test is a SKIP line.
  printf '%s\n' 'import sys' 'if "--test" in sys.argv:' '    print("local self-test")' > "$t/r/scripts/check_content_local.py"
  printf '%s\n' '# --test is named only in this comment' 'print("a gate with no self-test")' > "$t/r/scripts/code_standard_gate.py"
  out="$(c)"
  ok "full lane: the self-test of a project's own finders runs" "$(printf '%s\n' "$out" | grep -c '^PASS  check_content_local self-test')" 1
  ok "an extension file with no self-test is a SKIP line" "$(printf '%s\n' "$out" | grep -c '^SKIP  code_standard_gate self-test')" 1
  ok "fast lane: a new extension file runs its self-test" "$(c --fast | grep -c '^PASS  check_content_local self-test')" 1
  g add -A; g commit -q -m "extension files"; g update-ref refs/remotes/origin/main HEAD
  ok "fast lane: an unchanged extension file is not tested again" "$(c --fast | grep -c 'check_content_local self-test')" 0
  echo "# changed" >> "$t/r/scripts/check_content_scan.py"
  ok "fast lane: a change to the kit file it extends runs it" "$(c --fast | grep -c '^PASS  check_content_local self-test')" 1
  printf '%s\n' 'import sys' 'if "--test" in sys.argv:' '    raise SystemExit(1)' > "$t/r/scripts/check_content_local.py"
  c >/dev/null; ok "a failing self-test of an extension file fails the run" "$?" 1
  # Package mode (scripts/kit_package.py): enabled only when .check.lock explicitly sets "mode": "cached".
  printf '%s\n' '{"mode": "cached", "commit": "c0ffee", "kit_url": "https://example.invalid/kit", "files": {"scripts/gone.py": "x"}}' > "$t/r/.check.lock"
  out="$(cd "$t/r" && PATH="$nopkg" bash scripts/check.sh 2>&1)"
  ok "package mode with no package fails and names the install" "$(printf '%s\n' "$out" | grep -c -e '^FAIL  kit package' -e 'install: scripts/check.sh --kit-install')" 2
  printf '%s\n' '{"mode": "cached", "commit": "c0ffee"}' > "$t/r/.check.lock"
  ok "a cached lock with no file list fails the package step, never skips it" "$(cd "$t/r" && PATH="$nopkg" bash scripts/check.sh 2>&1 | grep -c '^FAIL  kit package')" 1
  printf '%s\n' '{"mode": "cached", "commit": "c0ffee", "kit_url": "https://example.invalid/kit", "files": {"scripts/gone.py": "x"}}' > "$t/r/.check.lock"
  ok "package mode runs the package's verify" "$(cd "$t/r" && PATH="$s/pkgbin:$PATH" bash scripts/check.sh 2>&1 | grep -c '^PASS  kit package')" 1
  mkdir -p "$t/kitcache"
  out="$(cd "$t/r" && ARCHIMEDES_KIT_CACHE="$t/kitcache" PATH="$nokit" bash scripts/check.sh --kit-install 2>&1)"
  ok "--kit-install: pip refused by PEP 668 retries with --break-system-packages into per-SHA cache" "$(grep -c -- '--break-system-packages --target' "$s/pip.log")" 1
  ok "--kit-install: with no archimedes-kit command the package module writes the scripts" \
    "$(printf '%s\n' "$out" | grep -c '^KIT PACKAGE PASS: module --install$')" 1
  ok "the package step finds the package module with no archimedes-kit command" \
    "$(cd "$t/r" && ARCHIMEDES_KIT_CACHE="$t/kitcache" PATH="$nokit" bash scripts/check.sh 2>&1 | grep -c '^PASS  kit package')" 1
  rm -rf "$s/pip.log" "$t/kitcache/c0ffee"
  out="$(cd "$t/r" && ARCHIMEDES_KIT_CACHE="$t/kitcache" PIPERR="no network" PATH="$nokit" bash scripts/check.sh --kit-install 2>&1; echo "rc=$?")"
  ok "--kit-install: another pip error fails, shows it and makes no retry" \
    "$(printf '%s\n' "$out" | grep -c -e '^error: no network$' -e '^rc=1$')$(grep -c -- '--break-system-packages' "$s/pip.log")" 20
  mkdir -p "$t/nopython"; printf '#!/bin/sh\nexit 127\n' > "$t/nopython/python3"; chmod +x "$t/nopython/python3"
  ok "--kit-install: with no python3 it fails and says so" "$(cd "$t/r" && PATH="$t/nopython:$PATH" bash scripts/check.sh --kit-install 2>&1; echo "rc=$?")" \
    "FAIL  could not start python3, so the kit package is not installed
rc=1"
}

# group_auto_install: a fresh clone installs the kit package by itself; a vendored lock never does. It uses the repo of group_package.
group_auto_install() {
  local out
  # A fresh clone (every untracked kit script missing): one automatic --kit-install, said in one line; never in CI, and
  # never when a listed script is present (an edited copy must not be overwritten).
  rm -rf "$s/pip.log" "$t/kitcache/c0ffee"; rm -f "$t/r/scripts/gone.py"
  out="$(cd "$t/r" && unset CHECK_NO_AUTO_KIT GITHUB_ACTIONS && ARCHIMEDES_KIT_CACHE="$t/kitcache" PATH="$nokit" bash scripts/check.sh 2>&1)"
  ok "a fresh clone runs --kit-install once and says so" \
    "$(printf '%s\n' "$out" | grep -c -e '^KIT PACKAGE: not installed (fresh clone): running scripts/check.sh --kit-install once$' \
      -e '^KIT PACKAGE PASS: module --install$')$(grep -c -- '-m pip install' "$s/pip.log")" 22
  rm -rf "$s/pip.log" "$t/kitcache/c0ffee"; printf 'edited\n' > "$t/r/scripts/gone.py"
  ok "a present untracked kit script: no automatic install" \
    "$(cd "$t/r" && unset CHECK_NO_AUTO_KIT GITHUB_ACTIONS && ARCHIMEDES_KIT_CACHE="$t/kitcache" PATH="$nokit" bash scripts/check.sh 2>&1 | grep -c 'fresh clone')$([ -f "$s/pip.log" ] && echo pip)" 0
  rm -f "$t/r/scripts/gone.py"
  ok "in CI (GITHUB_ACTIONS set): no automatic install" \
    "$(cd "$t/r" && unset CHECK_NO_AUTO_KIT && GITHUB_ACTIONS=true ARCHIMEDES_KIT_CACHE="$t/kitcache" PATH="$nokit" \
      bash scripts/check.sh 2>&1 | grep -c 'fresh clone')$([ -f "$s/pip.log" ] && echo pip)" 0
  ok "the fast lane: no automatic install" \
    "$(cd "$t/r" && unset CHECK_NO_AUTO_KIT GITHUB_ACTIONS && ARCHIMEDES_KIT_CACHE="$t/kitcache" PATH="$nokit" \
      bash scripts/check.sh --fast 2>&1 | grep -c 'fresh clone')$([ -f "$s/pip.log" ] && echo pip)" 0
  ok "a --cached run: no automatic install" \
    "$(cd "$t/r" && unset CHECK_NO_AUTO_KIT GITHUB_ACTIONS && ARCHIMEDES_KIT_CACHE="$t/kitcache" PATH="$nokit" \
      bash scripts/check.sh --cached 2>&1 | grep -c 'fresh clone')$([ -f "$s/pip.log" ] && echo pip)" 0
  out="$(cd "$t/r" && unset CHECK_NO_AUTO_KIT GITHUB_ACTIONS && ARCHIMEDES_KIT_CACHE="$t/kitcache" PIPERR="no network" PATH="$nokit" \
    bash scripts/check.sh 2>&1)"
  ok "a failed automatic install says so and stamps the lock commit" \
    "$(printf '%s\n' "$out" | grep -c 'not tried again for this lock commit')$(grep -c -- '-m pip install' "$s/pip.log")" 11
  ok "after a failed automatic install the next run does not try again" \
    "$(cd "$t/r" && unset CHECK_NO_AUTO_KIT GITHUB_ACTIONS && ARCHIMEDES_KIT_CACHE="$t/kitcache" PIPERR="no network" PATH="$nokit" \
      bash scripts/check.sh 2>&1 | grep -c 'fresh clone')$(grep -c -- '-m pip install' "$s/pip.log")" 01
  rm -f "$s/pip.log" "$(git -C "$t/r" rev-parse --absolute-git-dir)/kit-auto-install-failed"
  ok "CHECK_NO_AUTO_KIT set: no automatic install" \
    "$(cd "$t/r" && unset GITHUB_ACTIONS && ARCHIMEDES_KIT_CACHE="$t/kitcache" PATH="$nokit" bash scripts/check.sh 2>&1 | grep -c 'fresh clone')$([ -f "$s/pip.log" ] && echo pip)" 0
  # B1 regression: vendored .check.lock (no "mode": "cached") with missing tracked script must NOT trigger kit package or --kit-install.
  printf '%s\n' '{"commit": "c0ffee", "kit_url": "https://example.invalid/kit", "files": {"scripts/gone.py": "x"}}' > "$t/r/.check.lock"
  ok "vendored lock with missing script does not trigger kit package" "$(c | grep -c 'kit package')" 0
  ok "vendored lock with missing script: --kit-install does nothing and creates no file" \
    "$(c --kit-install; echo "rc=$?"; [ ! -e "$t/r/scripts/gone.py" ] && echo missing)" 'KIT PACKAGE: not used (.check.lock does not set "mode": "cached")
rc=0
missing'
  g add -f .check.lock; printf 'x\n' > "$t/r/scripts/gone.py"; g add -f scripts/gone.py
  ok "with vendored lock and tracked script there is no package step" "$(c | grep -c 'kit package')" 0
  ok "with vendored lock and tracked script --kit-install does nothing" "$(c --kit-install; echo "rc=$?")" 'KIT PACKAGE: not used (.check.lock does not set "mode": "cached")
rc=0'
}
# Test DECISIONS approval quotes, review records, and docs gates.
group_docs() {
  local out rc
  # T6 gate regression (F01): check.sh must run log_check.py --decisions and fail on an unquoted DECISIONS.md row.
  cp "$here/log_check.py" "$t/r/scripts/log_check.py"
  mkdir -p "$t/r/docs"
  printf '%s\n' '# Decisions' '' '## Decisions' '' '| Date | Decision | By | Replaces |' '|---|---|---|---|' \
    '| 2026-12-01 | Sample unquoted decision | the Administrator | - |' > "$t/r/docs/DECISIONS.md"
  out="$(c)"; rc=$?
  ok "T6 gate runs decisions approval quote and only warns on an unquoted row (owner, 2026-12-08)" "$rc:$(printf '%s\n' "$out" | grep -c '^WARN  decisions approval quote')" "0:1"
  printf '%s\n' '# Decisions' '' '## Decisions' '' '| Date | Decision | By | Replaces |' '|---|---|---|---|' \
    '| 2026-12-01 | Sample quoted decision | the Administrator: "I approve" (2026-12-01) | - |' > "$t/r/docs/DECISIONS.md"
  out="$(c)"; rc=$?
  ok "T6 gate passes on quoted DECISIONS.md row" "$rc:$(printf '%s\n' "$out" | grep -c '^PASS  decisions approval quote')" "0:1"
  # Docs-only path filter: when only docs/*.md or .agents/rules/*.md changed against origin/main, full lane skips
  # unchanged script self-tests while still running repo checks; CHECK_ALL=1 forces all self-tests.
  g add -A && g commit -qm "baseline" && g update-ref refs/remotes/origin/main HEAD
  printf '# Note\n' > "$t/r/docs/note.md"
  out="$(c)"; rc=$?
  ok "docs-only full lane skips unchanged self-tests and still runs repo checks" \
    "$rc:$(printf '%s\n' "$out" | grep -c '^SKIP .*docs-only change'):$(printf '%s\n' "$out" | grep -c '^PASS  decisions approval quote')" "0:1:1"
  ok "docs-only full lane: check.local.sh gets CHECK_DOCS_ONLY=1" "$(cat "$t/r/.git/local-docs")" 1
  # A docs-only run must not read as a full test run: its stamp and receipt name the "docs" lane (the note is committed
  # for a clean tree), and a full --cached run does not accept that stamp.
  g add -A && g commit -qm "docs note"
  rm -f "$t/r/.git/check-pass"; c >/dev/null
  ok "docs-only full lane: the stamp names the docs lane" "$(cut -d' ' -f1 "$t/r/.git/check-pass")" docs
  ok "docs-only full lane: the receipt names the docs lane" "$(cut -d' ' -f2- "$t/r/.git/check-receipt")" "docs PASS"
  ok "a full --cached run does not accept a docs stamp" "$(c --cached | grep -c 'cached')" 0
  rm -f "$t/r/.git/check-pass"; CHECK_ALL=1 c >/dev/null
  ok "docs-only change with CHECK_ALL=1: the stamp names the full lane" "$(cut -d' ' -f1 "$t/r/.git/check-pass")" full
  rm -f "$t/r/.git/local-docs"; CHECK_ALL=1 c >/dev/null
  ok "docs-only change with CHECK_ALL=1: check.local.sh gets CHECK_DOCS_ONLY=0" "$(cat "$t/r/.git/local-docs")" 0
  out="$(CHECK_ALL=1 c)"; rc=$?
  ok "CHECK_ALL=1 overrides docs-only skip and runs self-tests" \
    "$rc:$(printf '%s\n' "$out" | grep -c '^SKIP .*docs-only change'):$(printf '%s\n' "$out" | grep -c '^PASS  log_check self-test')" "0:0:1"
  mkdir -p "$t/r/.agents/rules" && printf '# Rule\n' > "$t/r/.agents/rules/r.md"
  out="$(c)"; rc=$?
  ok ".agents/rules/*.md stays in docs-only fast path" \
    "$rc:$(printf '%s\n' "$out" | grep -c '^SKIP .*docs-only change')" "0:1"
  mkdir -p "$t/r/docs/brand" && printf '# Brand\n' > "$t/r/docs/brand/x.md"
  out="$(c)"; rc=$?
  ok "docs/brand/*.md exits docs-only fast path and runs self-tests" \
    "$rc:$(printf '%s\n' "$out" | grep -c '^SKIP .*docs-only change'):$(printf '%s\n' "$out" | grep -c '^PASS  log_check self-test')" "0:0:1"
  rm -rf "$t/r/docs/brand"
  for g in templates rules; do
    mkdir -p "$t/r/docs/$g" && printf '# Guard doc\n' > "$t/r/docs/$g/x.md"
    out="$(c)"; rc=$?
    ok "docs/$g/*.md exits docs-only fast path and runs self-tests" \
      "$rc:$(printf '%s\n' "$out" | grep -c '^SKIP .*docs-only change'):$(printf '%s\n' "$out" | grep -c '^PASS  log_check self-test')" "0:0:1"
    rm -rf "$t/r/docs/$g"
  done
  rm -rf "$t/r/docs/note.md" "$t/r/.agents"
  # "@kit-tree" self-tests (here a fake drift) run for a doc that a project keeps, not for a kit_doc; --record needs them all.
  printf '%s\n' 'print("fake drift self-test")' > "$t/r/scripts/drift.py"
  g add -A && g commit -qm "drift" && g update-ref refs/remotes/origin/main HEAD
  mkdir -p "$t/r/docs/reviews"; printf '# Review\n' > "$t/r/docs/reviews/r.md"
  out="$(c)"
  ok "a kit-only doc runs no @kit-tree self-test" "$(printf '%s\n' "$out" | grep -c 'drift self-test')" 0
  printf '# Note\n' > "$t/r/docs/note.md"
  ok "a doc that a project keeps runs the @kit-tree self-tests" "$(c | grep -c '^PASS  drift self-test')" 1
  rm -rf "$t/r/docs/note.md" "$t/r/docs/reviews"
}
# Test CHECK_SHARD=i/n partitioning and full-lane step union.
group_shard() {
  local all union i
  # CHECK_SHARD=i/n (S2): the 3 shards together run each step of the full lane exactly once, pinned heavy steps included.
  printf '%s\n' 'import sys' 'print("fake self-test") if "--test" in sys.argv else None' > "$t/r/scripts/code_standard.py"
  for f in code_standard_test check_content check_content_test token_log token_log_test merge_rows merge_rows_test; do
    printf '%s\n' 'print("fake self-test")' > "$t/r/scripts/$f.py"
  done
  g add -A; g commit -q -m "pinned steps"; g update-ref refs/remotes/origin/main HEAD
  all="$(c | steps)"
  union="$(for i in 1 2 3; do CHECK_SHARD="$i/3" c | steps; done | sort)"
  ok "the full lane has steps to share, the pinned ones too" \
    "$(printf '%s\n' "$all" | grep -c -e '^code_standard self-test$' -e '^check_content self-test$' -e '^token_log self-test$')" 3
  ok "the union of the 3 shards is the full step list, each step once" "$union" "$all"
  ok "each shard owns at least one step" "$(for i in 1 2 3; do CHECK_SHARD="$i/3" c | steps | grep -c .; done | grep -c '^0$')" 0
  ok "a shard names its shard in the TIME line" "$(CHECK_SHARD=2/3 c | grep -c '^TIME  full lane shard 2/3 ')" 1
  rm -f "$t/r/.git/check-pass"; CHECK_SHARD=1/3 c >/dev/null
  ok "a shard writes no stamp" "$( [ -f "$t/r/.git/check-pass" ] && echo stamp || echo none)" none
  CHECK_SHARD=4/3 c >/dev/null 2>&1; ok "CHECK_SHARD out of range exits 2" "$?" 2
  CHECK_SHARD=x c >/dev/null 2>&1; ok "a bad CHECK_SHARD exits 2" "$?" 2
  CHECK_SHARD=1/3 c --record >/dev/null 2>&1; ok "--record with CHECK_SHARD exits 2" "$?" 2
  ok "CHECK_SERIAL=1 and CHECK_JOBS=1 run the same steps" "$(CHECK_SERIAL=1 c | steps):$(CHECK_JOBS=1 c | steps)" "$all:$all"
}

# soft_fail (in check.sh) must never turn a broken guard or a big lint failure into a warning (audit ION-4, SCH-3).
group_softfail() {
  local x f="$base/softfail.sh" d="$base/softfail" name missing; mkdir -p "$d"
  { echo 'set -uo pipefail'; sed -n '/^soft_fail() {/,/^}/p' "$self"; } >"$f"
  # sf FILE-NAME OUT [RC]: HARD or SOFT, as soft_fail answers for that step name, output file and exit code (default 1)
  sf() { bash -c ". '$f'; soft_fail \"\$1\" \"\$2\" \"\$3\" && echo SOFT || echo HARD" _ "$1" "$2" "${3:-1}"; }
  python3 -c "print('\n'.join('x.py:1:1: F401 unused' for _ in range(2000)))" >"$d/big"
  ok "soft_fail: 2,000 lint findings are hard" "$(sf 'python lint' "$d/big")" HARD
  echo "CODE-STANDARD fail: x" >"$d/cs"
  ok "soft_fail: a lint failure with no rule code is hard" "$(sf 'python lint' "$d/cs")" HARD
  printf 'x.py:1:1: E501 long\n' >"$d/e5"
  ok "soft_fail: only E501 findings are soft" "$(sf 'python lint' "$d/e5")" SOFT
  printf 'x.py:1:1: E501 long\nx.py:2:1: E502 y\n' >"$d/e52"
  ok "soft_fail: E501 and another rule is hard" "$(sf 'python lint' "$d/e52")" HARD
  printf '  File "a"\nSyntaxError: bad\n' >"$d/se"
  # The result line of each soft checker, as its script prints it (fin NAME). A checker that did not do its work prints none: hard.
  fin() {
    case "$1" in
      "instructions"*) echo "INSTRUCTIONS FAIL: 2 findings in 9 files" ;; "skills well-formed") echo "FAIL skills/x/SKILL.md: name" ;;
      "site from README") echo "SITE FAIL" ;; "teams card") echo "TEAMS CARD FAIL: docs/TEAMS_CARD.md is out of date" ;;
      "usaf palette") echo "USAF FAIL a colour" ;; "app tiles") echo "TILES FAIL: 1 finding(s)" ;;
      "generated marks") echo "MARKS CHECK FAIL: stale, run --write: x" ;; "readme scripts") echo "README SCRIPTS FAIL: 1 findings" ;;
      "release guard") echo "RELEASE GUARD FAIL: 1 findings" ;; "fleet reuse") echo "FLEET REUSE FAIL: 1 finding(s) (role=app)" ;;
      "fleet guard") echo "FLEET GUARD FAIL (1 findings)" ;; "python lint") echo "x.py:1:1: E501 long" ;;
      "project log"|"decisions approval quote"|"plan coverage"*) echo "LOG CHECK FAIL: 1 finding(s)" ;; *) echo "FAIL  a finding" ;;
    esac
  }
  : >"$d/em"; printf 'python3: can%st open file: Invalid argument\n' "'" >"$d/noopen"; printf 'x: No module named y\n' >"$d/nomod"
  printf 'x: No such file or directory\n' >"$d/nofile"; printf 'x: Permission denied\n' >"$d/noperm"; printf 'fatal: not a git repository\n' >"$d/nogit"
  printf 'FAIL  a finding\n' >"$d/plain"
  missing=""; for name in "usaf palette" "teams card" "app tiles" "instructions" "readme scripts" "fleet reuse" "release guard" "project log" \
      "skills well-formed" "site from README" "generated marks" "decisions approval quote" "plan coverage x" "fleet guard" "python lint"; do
    fin "$name" >"$d/fin"; { fin "$name"; echo 'Traceback (most recent call last):'; } >"$d/trace"
    missing+="$(sf "$name" "$d/fin")$(for x in fin:2 fin:3 fin:127 trace em noopen nomod nofile noperm nogit se plain; do
      sf "$name" "$d/${x%:*}" "$(case "$x" in *:*) echo "${x#*:}" ;; *) echo 1 ;; esac)"; done | sort -u | tr -d '\n') "
  done
  ok "a soft step warns only on its checker's own result line and exit code 1" "$(tr ' ' '\n' <<<"$missing" | sort -u | tr -d '\n')" SOFTHARD
  echo 'USAF FAIL --app-root x is not a folder: nothing would be scanned' >"$d/noroot"
  ok "soft_fail: usaf palette with no folder to scan is hard" "$(sf 'usaf palette' "$d/noroot")" HARD
  { echo '[FR-2] scripts/gov/x.ps1: forks HttpListener'; fin "fleet reuse"; } >"$d/fr2"; { echo '[FR-5] x'; echo '[FR-2-READ] x'; fin "fleet reuse"; } >"$d/fr5"
  ok "fleet reuse: FR-2 is hard, a zip read and another rule are soft" "$(sf 'fleet reuse' "$d/fr2")$(sf 'fleet reuse' "$d/fr5")" HARDSOFT
  # Each row of tests/check_steps.txt: the mark is what soft_fail answers for a finding, in and out of GitHub Actions.
  local list="$here/../tests/check_steps.txt" mark scope want; missing=""; : >"$d/none"
  while read -r mark scope name; do
    case "$mark" in ''|'#'*|mixed) continue ;; esac
    want=HARD; [ "$mark" = soft ] && want=SOFT
    fin "$name" >"$d/fin"
    [ "$(GITHUB_ACTIONS='' sf "$name" "$d/fin")" = "$want" ] || missing+="$name ($mark, scope $scope); "
    [ "$mark" = soft ] || [ "$(GITHUB_ACTIONS=true sf "$name" "$d/fin")" = HARD ] || missing+="$name (in Actions); "
  done <"$list"
  ok "each step is hard or soft as tests/check_steps.txt says" "$missing" ""
  ok "a mixed step with no output, or with a safety finding, is hard" \
    "$(sf 'fleet guard' "$d/none"; sf 'python lint' "$d/none"; { echo 'FG-ASCII x'; fin "fleet guard"; } >"$d/fa"; sf 'fleet guard' "$d/fa"
       echo 'x.py:1:1: F821 y' >"$d/f8"; sf 'python lint' "$d/f8")" \
    "$(printf 'HARD\nHARD\nHARD\nHARD')"
  # Each step name that check.sh writes as a plain word is a row of the list (also one that only an app runs).
  missing=""
  while IFS= read -r name; do grep -qE "^(hard|soft|mixed) +(kit|kit-full|app) +$name\$" "$list" || missing+="$name; "; done \
    < <(grep -vE '^[[:space:]]*#' "$self" | grep -oE '\b(run|skip) "[^"$]+"' | sed -E 's/^(run|skip) "//; s/"$//; s/ \(.*//' | sort -u)
  ok "each step name of check.sh is in tests/check_steps.txt" "$missing" ""
}
# The kit's step list, the WARNED line and the counts of the result line.
group_steplist() {
  local out rc
  out="$(c)"; ok "no kit.config.json: no step list step" "$(grep -c 'step list' <<<"$out")" 0
  ok "a run with no warning has no WARNED line" "$(grep -c '^WARNED' <<<"$out")$(tail -n 1 <<<"$out" | grep -c ' 0 warned, ')" 01
  printf '{}\n' >"$t/r/kit.config.json"
  ok "the kit with no list fails" "$(c | grep -c 'tests/check_steps.txt is missing or empty')" 1
  mkdir -p "$t/r/tests"
  printf '%s\n' '# a comment' >"$t/r/tests/check_steps.txt"
  # A first run with an empty list names every step of this repo; these names make the list.
  c | sed -nE 's/^      FAIL  the step "(.*)" is not in .*/hard kit \1/p' | sed -E 's/ kit (bandit|gitleaks)$/ kit-full \1/' >"$t/rows"; cat "$t/rows" >>"$t/r/tests/check_steps.txt"
  ok "the list names the steps of the test repo" "$([ "$(grep -c . "$t/rows")" -ge 5 ] && echo yes)" yes
  g add -A; g commit -q -m list; g update-ref refs/remotes/origin/main HEAD
  out="$(c)"; ok "a full list passes" "$?:$(grep -c '^PASS  step list$' <<<"$out")" 0:1
  ok "a full list passes in the fast lane, where unchanged self-tests do not run" "$(c --fast | grep -c '^PASS  step list$')" 1
  ok "a full list passes in a shard" "$(for i in 1 2 3; do CHECK_SHARD="$i/3" c; done | grep -c '^PASS  step list$')" 1
  mv "$t/r/scripts/stop_check.py" "$t/stop_check.py"
  out="$(c)"; ok "a deleted script fails the run and names its step" "$?:$(grep -c 'the step "stop_check self-test" did not start' <<<"$out")" 1:1
  mv "$t/stop_check.py" "$t/r/scripts/stop_check.py"
  cp "$t/r/scripts/check.sh" "$t/check.sh"; sed -i '/^selftest timeline /d' "$t/r/scripts/check.sh"
  out="$(c --fast)"; ok "a step removed from check.sh fails the fast lane and names it" "$?:$(grep -c 'the step "timeline self-test" did not start' <<<"$out")" 1:1
  mv "$t/check.sh" "$t/r/scripts/check.sh"
  # A soft step that finds something: WARN, counted apart from the passed steps and named on the WARNED line.
  printf '%s\n' 'import sys' 'sys.exit("LOG CHECK FAIL: 1 finding(s)" if "--decisions" in sys.argv else 0)' >"$t/r/scripts/log_check.py"
  rm "$t/r/kit.config.json"; out="$(c)"; rc=$?
  ok "a soft finding: exit 0, one WARN line, named on the WARNED line" \
    "$rc:$(grep -c '^WARN  decisions approval quote' <<<"$out"):$(grep -c '^WARNED: decisions approval quote$' <<<"$out")" 0:1:1
  ok "a soft finding is counted as warned, not as passed" \
    "$(tail -n 1 <<<"$out" | sed -E 's/.*: ([0-9]+) passed, ([0-9]+) warned.*/\1 \2/')" "$(grep -c '^PASS  ' <<<"$out") 1"
}

# Make a fake Anax cache with the real kit files, a fake tools/anax_app.py and the function lock (it writes the lock file).
# The caller declares cm and cache as local; both are set here.
anax_cache() {
  local f; cm=cccccccccccccccccccccccccccccccccccccccc
  cache="$t/r/.anax-cache/$cm"
  for f in anax_warm.py anax_stub.py tile_check.py; do cp "$here/$f" "$t/r/scripts/$f"; done
  for f in scripts/usaf_palette.py docs/brand/usaf.json docs/brand/usaf.css scripts/build_teams_card.py \
           docs/templates/TEAMS_CARD.md docs/brand/tiles.json; do
    mkdir -p "$(dirname "$cache/$f")"; cp "$here/../$f" "$cache/$f"
  done
  mkdir -p "$cache/tools"
  printf '%s\n' "CACHE_DIR, DEFAULT_MANIFEST = '.anax-cache', 'scripts/paste_bundles.json'" 'def parser(): pass' \
    'def open_url(url, timeout=60): raise OSError("offline")' \
    'import json' 'def read_lock(d): return json.loads((d / "anax.lock.json").read_text()), d / "anax.lock.json"' \
    'import shutil' \
    "def fetch_locked(lock, cache_root, opener=None):  # the fake fetch: copy a missing file from the kit
    for f in lock['files']:
        dest = cache_root / lock['commit'] / f['path']
        if not dest.is_file(): dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy('$here/../' + f['path'], dest)
    return cache_root
if __name__ == '__main__':  # the fake manifest command: a round id must start with R
    import sys, pathlib
    bad = sys.argv[1] == 'manifest' and [b for b in json.loads(pathlib.Path('scripts/paste_bundles.json').read_text())['bundles'] if b['round'][0] != 'R']
    sys.exit('FAIL bundles/0/round' if bad else 0)" > "$cache/tools/anax_app.py"
  # lock ARGS: write scripts/anax.lock.json listing tools/anax_app.py and the given cached paths
  lock() {
    local rel rows="" sep=""
    for rel in tools/anax_app.py "$@"; do
      rows+="$sep{\"path\": \"$rel\", \"sha256\": \"$(sha256sum "$cache/$rel" | cut -d' ' -f1)\"}"; sep=", "
    done
    printf '{"repo": "rhope-ops/anax", "commit": "%s", "files": [%s]}\n' "$cm" "$rows" > "$t/r/scripts/anax.lock.json"
  }
}
# Test the locked UI checks of kit v2.2.0 (plan docs/plans/2026-12-17-ui-move-locked-checks.md): an app runs the copies
# its Anax lock pins, each checked by SHA-256; a leftover is never run; nothing skips without a line. Offline: a fake
# locked tools/anax_app.py whose fetch does nothing, and the real kit files as the "Anax" copies.
group_anaxlock() {
  local cm cache out all good; anax_cache
  all="scripts/usaf_palette.py docs/brand/usaf.json docs/brand/usaf.css scripts/build_teams_card.py docs/templates/TEAMS_CARD.md docs/brand/tiles.json"
  # shellcheck disable=SC2086
  lock $all
  printf '.anax-cache/\n' > "$t/r/.gitignore"
  mkdir -p "$t/r/app"; printf 'body { color: var(--usaf-ink); }\n' > "$t/r/app/x.css"
  printf '# Demo\n\nA demo app.\n' > "$t/r/README.md"
  python3 "$cache/scripts/build_teams_card.py" --repo-root "$t/r" --output "$t/r/docs/TEAMS_CARD.md" >/dev/null 2>&1
  g add -A; g commit -q -m lock; good="$(g rev-parse HEAD)"
  # st NAME: the PASS, WARN or FAIL word of step NAME in the run output on stdin (none when the step did not run)
  st() { sed -En "s/^(PASS|WARN|FAIL)  $1( .*)?\$/\\1/p" | head -n 1; }
  out="$(c)"
  ok "locked: usaf palette runs the locked copy and passes" "$(st 'usaf palette' <<<"$out")" PASS
  ok "locked: teams card runs the locked copy and passes" "$(st 'teams card' <<<"$out")" PASS
  ok "locked: app tiles checks against the locked tiles.json and passes" "$(st 'app tiles' <<<"$out")" PASS
  rm -f "$cache/scripts/usaf_palette.py" "$cache/docs/brand/tiles.json"   # a cold cache: the warm-up runs before the steps
  out="$(c)"
  ok "cold cache: the warm-up fills it before usaf palette" "$(st 'usaf palette' <<<"$out")" PASS
  ok "cold cache: the warm-up fills it before app tiles" "$(st 'app tiles' <<<"$out")" PASS
  printf 'body { color: var(--fulcrum-primary); }\n' > "$t/r/app/x.css"
  printf 'old\n' >> "$t/r/docs/TEAMS_CARD.md"
  printf 'see alpha-app-%s.svg\n' cream > "$t/r/notes.md"; g add -A; g commit -q -m bad  # built here: no retired name in this file
  out="$(c)"
  ok "locked: a fulcrum reference in the app is found" "$(st 'usaf palette' <<<"$out")" WARN
  ok "locked: a stale Teams card is found" "$(st 'teams card' <<<"$out")" WARN
  ok "locked: a retired tile name is found" "$(st 'app tiles' <<<"$out")" WARN
  # Python on Windows: CR LF, and a second CR as a here-string can add. The steps read the same files and find the same faults.
  local real cr="$t/crlock"; real="$(command -v python3)"; mkdir -p "$cr"
  printf '#!/bin/bash\n"%s" "$@" | perl -pe "s/\\r?\\n/\\r\\r\\n/"\nexit "${PIPESTATUS[0]}"\n' "$real" >"$cr/python3"; chmod +x "$cr/python3"
  out="$(cd "$t/r" && PATH="$cr:$PATH" bash scripts/check.sh 2>&1 | tr -d '\r')"
  ok "locked, python3 output with CR: each step finds the fault in the same file" \
    "$(st 'usaf palette' <<<"$out")$(st 'teams card' <<<"$out")$(st 'app tiles' <<<"$out"):$(grep -c "can't open file\|did not start\|is missing: in an app" <<<"$out")" "WARNWARNWARN:0"
  ok "locked, python3 output with CR: the finding names the app file" "$(grep -c 'app/x.css' <<<"$out")" 1
  # A path that is no file, or a list that is too short: the check did not start, and the step fails (never a WARN).
  cp "$t/r/scripts/anax_warm.py" "$t/warm.bak"
  printf 'import sys\nif "--path" in sys.argv:\n    print("\\n".join("/none/" + a for a in sys.argv[sys.argv.index("--path") + 1:]))\n' > "$t/r/scripts/anax_warm.py"
  out="$(c)"
  ok "locked: a path that is no file fails each of the 3 steps" \
    "$(st 'usaf palette' <<<"$out")$(st 'teams card' <<<"$out")$(st 'app tiles' <<<"$out"):$(grep -c 'no such file, so the check did not start: /none/' <<<"$out")" "FAILFAILFAIL:3"
  printf 'print("%s/README.md")\n' "$t/r" > "$t/r/scripts/anax_warm.py"; out="$(c)"
  ok "locked: a short list of paths fails" "$(st 'usaf palette' <<<"$out")$(st 'teams card' <<<"$out"):$(grep -c 'anax_warm.py gave 1 paths for' <<<"$out")" "FAILFAIL:2"
  cp "$t/warm.bak" "$t/r/scripts/anax_warm.py"
  ok "tile_check with no tiles.json did not start: exit code 2" "$(cd "$t/r" && python3 scripts/tile_check.py --tiles /none/t.json >/dev/null 2>&1; echo $?)" 2
  # (d) a local leftover that always passes is never run, and is named
  printf 'import sys\nsys.exit(0)\n' > "$t/r/scripts/usaf_palette.py"; g add -A; g commit -q -m leftover
  out="$(c)"
  ok "leftover: an edited local copy hides no finding" "$(st 'usaf palette' <<<"$out")" WARN
  ok "leftover: the run names the leftover" "$(grep -c 'scripts/usaf_palette.py is a leftover' <<<"$out")" 1
  cp "$here/build_teams_card.py" "$t/r/scripts/build_teams_card.py"; mkdir -p "$t/r/docs/brand"
  cp "$here/../docs/brand/tiles.json" "$t/r/docs/brand/tiles.json"; g add -A; g commit -q -m leftovers2
  out="$(c)"
  ok "leftover: the card and tiles leftovers are named too" \
    "$(grep -c 'scripts/build_teams_card.py is a leftover\|docs/brand/tiles.json is a leftover' <<<"$out")" 2
  g rm -q scripts/build_teams_card.py docs/brand/tiles.json; g commit -q -m rmleft
  git -C "$t/r" checkout -q "$good" -- app/x.css docs/TEAMS_CARD.md; g rm -q notes.md scripts/usaf_palette.py; g commit -q -m clean
  # (b) a cached data file with another hash; (c) no cached file; (e) a lock that does not list a file
  printf '/* edited */\n' >> "$cache/docs/brand/usaf.css"
  ok "a cached file with another SHA-256 fails" "$(c | grep -c 'usaf.css has another SHA-256')" 1
  cp "$here/../docs/brand/usaf.css" "$cache/docs/brand/usaf.css"
  printf '# edited\n' >> "$cache/scripts/usaf_palette.py"
  ok "a cached script with another SHA-256 fails" "$(c | grep -c 'usaf_palette.py has another SHA-256')" 1
  cp "$here/usaf_palette.py" "$cache/scripts/usaf_palette.py"
  mv "$cache/docs/brand/tiles.json" "$t/tiles.json"
  ok "no cached file fails (the resolver never fetches)" \
    "$(cd "$t/r" && python3 scripts/anax_warm.py --app-root . --path docs/brand/tiles.json 2>&1 | grep -c 'no cached docs/brand/tiles.json')" 1
  mv "$t/tiles.json" "$cache/docs/brand/tiles.json"
  lock scripts/usaf_palette.py docs/brand/usaf.json scripts/build_teams_card.py docs/templates/TEAMS_CARD.md docs/brand/tiles.json
  g add -A; g commit -q -m partial
  ok "a lock that does not list a file fails (relock)" "$(c | grep -c 'does not list docs/brand/usaf.css: relock')" 1
  lock; g add -A; g commit -q -m none
  ok "a lock that lists none of the files fails (relock)" "$(c | grep -c 'does not list scripts/usaf_palette.py, docs/brand/usaf.json')" 1
  # shellcheck disable=SC2086
  lock $all; g add -A; g commit -q -m full
  # (f) ANAX_DIR is read without a hash, with a WARNING; a missing file there fails
  out="$(cd "$t/r" && ANAX_DIR="$cache" bash scripts/check.sh 2>&1)"
  ok "ANAX_DIR: the step reads there and passes" "$(st 'usaf palette' <<<"$out")" PASS
  ok "ANAX_DIR: a missing file there fails" "$(cd "$t/r" && ANAX_DIR="$t/none" bash scripts/check.sh 2>&1 | grep -c 'ANAX_DIR is set but has no scripts/usaf_palette.py')" 1
  # (g) no lock: no UI and no card: no step; a Teams card: the step fails
  g rm -q scripts/anax.lock.json docs/TEAMS_CARD.md; g commit -q -m nolock
  out="$(c)"
  ok "no lock, no UI: no usaf or tiles step" "$(st 'usaf palette' <<<"$out")$(st 'app tiles' <<<"$out")" ""
  mkdir -p "$t/r/docs"; printf 'card\n' > "$t/r/docs/TEAMS_CARD.md"; g add -A; g commit -q -m card
  ok "no lock with a Teams card: the step fails" "$(c | grep -c 'no scripts/anax.lock.json: lock Anax engine-v88')" 1
  g rm -q docs/TEAMS_CARD.md; printf '<p>x</p>\n' > "$t/r/app/x.html"; g add -A; g commit -q -m page
  ok "no lock with an app page: usaf palette and app tiles fail" \
    "$(c | grep -c 'FAIL this repo has app pages or a Teams card but no scripts/anax.lock.json')" 2
}

# The step "app manifest": a bad round id fails; a missing jsonschema is a SKIP line by hand and a FAIL in CI.
# PowerShell suites: none starts in CI, and the step "ps51 suites" reads the caller of reusable-ps51.yml.
group_ps51() {
  # In CI no PowerShell suite starts here (docs/rules/powershell-tests.md), also in a manual run. The step "ps51 suites" is
  # red when the ps51 job would not run one.
  for v in GITHUB_ACTIONS=true CI=1; do
    ok "$v and no ps51 caller: no suite starts here" \
      "$(cd "$t/r" && env -u CI GITHUB_ACTIONS= $v bash scripts/check.sh --fast 2>&1 | grep -c 'so this run starts none: (none found)')" 1
  done
  mkdir -p "$t/r/.github/workflows" "$t/r/tests/ps"
  printf 'on: [push]\njobs:\n  r:\n    uses: o/k/.github/workflows/reusable-ps51.yml@v1\n' > "$t/r/.github/workflows/ps51-test.yml"
  ok "a ps51 caller that does not run on pull requests: red" \
    "$(cd "$t/r" && git add -A && GITHUB_ACTIONS=true bash scripts/check.sh --fast 2>&1 | grep -c '^      PS51-CALLER ')" 1
  printf 'on:\n  pull_request:\n    types: [closed]\njobs:\n  r:\n    uses: o/k/.github/workflows/reusable-ps51.yml@v1\n' \
    > "$t/r/.github/workflows/ps51-test.yml"
  ok "a ps51 caller whose types lack opened and synchronize: red" \
    "$(cd "$t/r" && git add -A && GITHUB_ACTIONS=true bash scripts/check.sh --fast 2>&1 | grep -c '^      PS51-CALLER ')" 1
  printf 'on:\n  pull_request:\n    types: [opened, synchronize]\njobs:\n  r:\n    uses: o/k/.github/workflows/reusable-ps51.yml@v1\n    with:\n      smoke_script: "tests/smoke.ps1"\n' \
    > "$t/r/.github/workflows/ps51-test.yml"
  : > "$t/r/tests/ps/Test-A.ps1"; : > "$t/r/tests/smoke.ps1"; g add -A
  ok "in Actions with a ps51 caller: the NOTE names test_dir Test-*.ps1 and the smoke_script" \
    "$(cd "$t/r" && GITHUB_ACTIONS=true bash scripts/check.sh --fast 2>&1 \
      | grep -c '^NOTE  the ps51 job runs these PowerShell suites on Windows PowerShell 5.1, so this run starts none: tests/ps/Test-A.ps1 tests/smoke.ps1$')" 1
  ok "CHECK_PS_BY_PS51=1 on a person's computer: no skip" \
    "$(cd "$t/r" && env -u CI CHECK_PS_BY_PS51=1 GITHUB_ACTIONS= bash scripts/check.sh --fast 2>&1 | grep -c 'so this run starts none')" 0
  rm -rf "$t/r/.github/workflows/ps51-test.yml" "$t/r/tests"; g add -A
  # PnP calls: powershell.exe where it is installed, else pwsh, else red. $none holds each program of the PATH but PowerShell.
  local d f v none="$t/none" win="$t/win" both="$t/both" log="$t/started"; mkdir -p "$none" "$win" "$both"; : > "$log"
  while IFS= read -r d; do
    for f in "$d"/*; do case "${f##*/}" in pwsh*|powershell*) ;; *) [ -x "$f" ] && [ ! -e "$none/${f##*/}" ] && ln -s "$f" "$none/";; esac; done
  done < <(tr ':' '\n' <<<"$PATH")
  for v in powershell.exe pwsh; do
    printf '#!/bin/sh\necho "%s $*" >> "%s"\nexit "${PNP_RC:-0}"\n' "$v" "$log" > "$both/$v"; chmod +x "$both/$v"
  done
  cp "$both/powershell.exe" "$win/"; : > "$t/r/scripts/Find-PnPCallFault.ps1"; g add -A
  ok "pnp calls: powershell.exe and no pwsh: the step runs" "$(PATH="$win:$none" c --fast | grep -c '^PASS  pnp calls$')" 1
  ok "pnp calls: a finding fails" "$(PNP_RC=1 PATH="$win:$none" c --fast | grep -c '^FAIL  pnp calls$')" 1
  ok "pnp calls: with both, pwsh does not start" "$(PATH="$both:$none" c --fast | grep -c '^PASS  pnp calls$') $(grep -c '^pwsh ' "$log")" "1 0"
  ok "pnp calls: no PowerShell is red, not a skip" "$(PATH="$none" c --fast | grep -A1 '^FAIL  pnp calls$' | grep -c 'no PowerShell here')" 1
  rm -f "$both/powershell.exe"
  ok "pnp calls: only pwsh: it runs the step" "$(PATH="$both:$none" c --fast | grep -c '^PASS  pnp calls$') $(grep -c '^pwsh ' "$log")" "1 1"
  rm -f "$t/r/scripts/Find-PnPCallFault.ps1"; g add -A
}
# Skips inside a passed step, shellcheck levels, the bandit file list and the content check in CI.
group_inner() {
  local out bin="$t/bin"; mkdir -p "$bin" "$t/r/pkg" "$t/r/tests"
  # In GitHub Actions the content check always runs. With no name list it does every other check, and says so.
  ci_content() { (cd "$t/r" && env -u PII_GUARD_DENYLIST PII_GUARD_DENYLIST_FILE="$t/none" GITHUB_ACTIONS=true bash scripts/check.sh --fast 2>&1); }
  cp "$here/check_content.py" "$here/check_content_scan.py" "$here/check_settings.py" "$t/r/scripts/"
  echo 'profile: dod' >"$t/r/.check"; g add -A; out="$(ci_content)"
  ok "in Actions the content check runs without the name list, and a NOTE says so" \
    "$(grep -c '^PASS  content check$' <<<"$out"):$(grep -c '^NOTE  content check in this job: every check but the names' <<<"$out")" 1:1
  printf 'mail sam.lee%sexample-unit.org\n' '@' >"$t/r/note.txt"; g add -A
  ok "in Actions an e-mail address in a tracked file is red" "$(ci_content | grep -c '^FAIL  content check$')" 1
  g rm -qf --cached note.txt .check; rm "$t/r/note.txt" "$t/r/.check" "$t/r"/scripts/check_content*.py "$t/r/scripts/check_settings.py"; g add -A
  # A part that a passed step left out: its line is printed and counted by name on one line at the end.
  printf '%s\n' 'echo "SKIP  part A: no tool"' 'echo "OK (skipped=2)"' 'echo "5 passed, 3 skipped in 0.1s"' 'echo "ok   case prints SKIP  x"' >"$t/r/scripts/check.local.sh"
  out="$(c)"; ok "a skip inside a passed step: printed, counted, and the run passes" \
    "$?:$(grep -c '^      SKIP  part A: no tool$' <<<"$out"):$(grep -c '^SKIPPED INSIDE A PASSED STEP: .*project checks (check.local.sh) (6)' <<<"$out")" 0:1:1
  printf '%s\n' 'echo "SKIP playwright package unavailable"' >"$t/r/scripts/check.local.sh"
  c >/dev/null; ok "a browser skip passes where no browser is installed" "$?" 0
  out="$(CHECK_PLAYWRIGHT_REQUIRED=1 c)"; ok "a browser skip fails where CI installed the browser" \
    "$?:$(grep -c '^FAIL  project checks (check.local.sh) (a browser test was skipped' <<<"$out")" 1:1
  printf '%s\n' 'echo "test_x (a.B) ... skipped '"'no chromium'"'"' >"$t/r/scripts/check.local.sh"
  CHECK_PLAYWRIGHT_REQUIRED=1 c >/dev/null; ok "a unittest browser skip fails there too" "$?" 1
  printf '%s\n' 'echo ok' >"$t/r/scripts/check.local.sh"
  # The step "shellcheck": a finding of level error fails, a lower one is a WARN line, a crash fails.
  printf '%s\n' 'import sys' 'sys.stdout.write("scripts/check.sh\0" if "--shell-files" in sys.argv else "")' >"$t/r/scripts/code_standard.py"; g add -A
  printf '#!/bin/sh\necho "a.sh:1:1: ${SC_LEVEL:-warning}: text [SC1]"; exit "${SC_RC:-1}"\n' >"$bin/shellcheck"; chmod +x "$bin/shellcheck"
  ok "shellcheck: a warning passes" "$(PATH="$bin:$PATH" c | grep -c '^PASS  shellcheck$')" 1
  ok "shellcheck: an error fails" "$(SC_LEVEL=error PATH="$bin:$PATH" c | grep -c '^FAIL  shellcheck$')" 1
  ok "shellcheck: a stop with exit 3 fails" "$(SC_RC=3 PATH="$bin:$PATH" c | grep -c '^FAIL  shellcheck$')" 1
  # bandit reads each tracked Python file outside tests/, not only scripts/.
  printf '#!/bin/sh\necho "$*" >"%s"\n' "$t/bandit-args" >"$bin/bandit"; chmod +x "$bin/bandit"
  : >"$t/r/pkg/a.py"; : >"$t/r/tests/b.py"; g add -A
  PATH="$bin:$PATH" c >/dev/null; ok "bandit reads scripts/ and pkg/, not tests/" "$(cat "$t/bandit-args")" "-q -ll -r scripts/ pkg/a.py"
}
# The paste manifest of an app, read by the schema of the locked engine.
group_manifest() {
  local cm cache; anax_cache; lock
  # st NAME: the PASS, WARN or FAIL word of step NAME in the run output on stdin
  st() { sed -En "s/^(PASS|WARN|FAIL)  $1( .*)?\$/\\1/p" | head -n 1; }
  mkdir -p "$t/js" "$t/nojs"; : > "$t/js/jsonschema.py"; echo 'raise ImportError("none")' > "$t/nojs/jsonschema.py"
  printf '{"bundles": [{"round": "R12"}]}\n' > "$t/r/scripts/paste_bundles.json"; g add -A; g commit -q -m manifest
  ok "app manifest: a good manifest passes" "$(PYTHONPATH="$t/js" c | st 'app manifest')" PASS
  ok "app manifest: no jsonschema is a SKIP line by hand" "$(PYTHONPATH="$t/nojs" GITHUB_ACTIONS='' c | grep -c '^SKIP  app manifest (jsonschema is missing')" 1
  printf '{"bundles": [{"round": "X12"}]}\n' > "$t/r/scripts/paste_bundles.json"; g add -A; g commit -q -m badmanifest
  ok "app manifest: a bad round id fails, in both lanes" "$(PYTHONPATH="$t/js" c | st 'app manifest')$(PYTHONPATH="$t/js" c --fast | st 'app manifest')" FAILFAIL
  ok "app manifest: no jsonschema in CI is no SKIP" "$(PYTHONPATH="$t/nojs" GITHUB_ACTIONS=true c | st 'app manifest')" FAIL
}

# ---- Run the groups: at most the core count at once ----
# ONLY="inner fail": those groups, for a person at work.
read -r -a groups <<<"${ONLY:-lanes imports fail lint env package docs shard softfail steplist anaxlock manifest inner ps51}"
max="$(nproc 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 2)"
case "$max" in ''|*[!0-9]*) max=2 ;; esac
(( BASH_VERSINFO[0] > 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] >= 3) )) || max=1
running=0
for name in "${groups[@]}"; do
  if [ "$running" -ge "$max" ]; then
    if [ "$max" -gt 1 ]; then wait -n; else wait; fi
    running=$((running - 1))
  fi
  (
    t="$base/$name"; mkdir -p "$t"; fails=0
    setup >"$t.setup" 2>&1 || { echo "FAIL $name: setup failed"; cat "$t.setup"; echo 1 >"$t.rc"; exit 1; }
    case "$name" in  # each group by name (a direct call, so shellcheck sees it)
      lanes) group_lanes ;; imports) group_imports ;; fail) group_fail ;; lint) group_lint ;; env) group_env ;;
      package) group_package; group_auto_install ;; docs) group_docs ;; shard) group_shard ;; softfail) group_softfail ;;
      steplist) group_steplist ;;
      anaxlock) group_anaxlock ;; manifest) group_manifest ;; inner) group_inner ;; ps51) group_ps51 ;;
      *) echo "FAIL unknown group $name"; fails=1 ;;
    esac
    echo "$fails" >"$t.rc"
  ) >"$base/$name.out" 2>&1 &
  running=$((running + 1))
done
wait
total=0
for name in "${groups[@]}"; do
  cat "$base/$name.out"
  [ "$(cat "$base/$name.rc" 2>/dev/null)" = 0 ] || { total=1; echo "FAIL group $name (a case failed, or the group did not finish)"; }
done
if [ "$total" = 0 ]; then echo "CHECK SELF-TEST PASS"; else echo "CHECK SELF-TEST FAIL"; exit 1; fi
exit 0
