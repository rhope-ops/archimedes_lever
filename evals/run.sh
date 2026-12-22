#!/usr/bin/env bash
# One eval run: evals/run.sh TASK RUN   (TASK: dod-t1 dod-t2 dod-t3 dod-h1 dod-h2 kit-t1 kit-t2 kit-t3 kit-h1 kit-h2; RUN: 1, 2 or 3)
# What it does: builds a fresh temp project (the kit layer, then the task fixture on top), runs the task headless
#   (`claude -p`, Sonnet, effort medium), runs the task grader, and appends one row to evals/RESULTS.md.
# Kit layer = AGENTS.md, CLAUDE.md, .claude/, .check and scripts/ of this repo (what a fleet project holds).
#   Headless runs get no claude.ai account preferences, so a run measures the kit layer only.
# Needs: claude, git, python3; pwsh for the dod-* graders (grader exit 2 = pwsh missing: no row is written).
# Env: EVAL_MAX_USD (default 3) is the spend cap of one run; EVAL_KEEP=1 keeps the temp folder.
# Network: the claude API only.  Writes: a temp folder, evals/RESULTS.md.  Credentials: the claude login of the caller.
# Prevents: a change to instructions, skills or agents that makes agents slower, costlier or worse, unseen.
set -u
[ $# -eq 2 ] || { echo "usage: evals/run.sh TASK RUN" >&2; exit 64; }
TASK=$1; RUN=$2; export PYTHONDONTWRITEBYTECODE=1
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(dirname "$HERE"); TDIR=$HERE/tasks/$TASK
[ -d "$TDIR/fixture" ] || { echo "no task $TASK" >&2; exit 64; }
case $RUN in 1|2|3) ;; *) echo "RUN must be 1, 2 or 3" >&2; exit 64;; esac
command -v claude >/dev/null || { echo "claude not on PATH" >&2; exit 2; }
case $TASK in dod-t1|dod-t2|dod-h1|dod-h2) command -v pwsh >/dev/null || { echo "pwsh not on PATH: the dod-t1, dod-t2, dod-h1 and dod-h2 graders need it; no run started" >&2; exit 2; };; esac

# shellcheck disable=SC2046  # one name for each word
unset $(git rev-parse --local-env-vars)  # started from a Git hook: "git init" below would write to the real repo
W=$(mktemp -d); OUT=$(mktemp)
cleanup() { [ "${EVAL_KEEP:-0}" = 1 ] || rm -rf "$W" "$OUT" "$OUT.err" "$OUT.grade"; }
trap cleanup EXIT
for p in AGENTS.md CLAUDE.md .claude .check scripts; do cp -r "$ROOT/$p" "$W/"; done
cp -r "$TDIR/fixture/." "$W/"
(cd "$W" && git init -q && git config user.email eval@example.invalid && git config user.name eval \
  && git add -A && git commit -qm "eval start" >/dev/null)

START=$(date +%s)
(cd "$W" && claude -p "$(cat "$TDIR/prompt.md")" --model sonnet --effort medium --output-format stream-json --verbose \
  --permission-mode acceptEdits --allowedTools Bash Read Edit Write Grep Glob --no-session-persistence \
  --max-budget-usd "${EVAL_MAX_USD:-3}" >"$OUT" 2>"$OUT.err")
CLAUDE_RC=$?
END=$(date +%s)

EVAL_ROOT=$ROOT "$TDIR/grade.sh" "$W" "$TDIR/fixture" >"$OUT.grade" 2>&1; GRC=$?
cat "$OUT.grade"
[ $GRC -eq 2 ] && { echo "grader could not run; no row written" >&2; exit 2; }
RESULT=$([ $GRC -eq 0 ] && echo pass || echo fail)
M=$(python3 "$HERE/metrics.py" "$OUT")
get() { echo "$M" | tr ' ' '\n' | sed -n "s/^$1=//p"; }
MIN=$(python3 -c "print(round(($END-$START)/60,1))")
DATE=$(TZ=America/Chicago date '+%Y-%m-%d %H:%M %Z')
COMMIT=$(git -C "$ROOT" rev-parse --short HEAD)
ERR=""; [ "$(get error)" = 1 ] && ERR=" (claude error, rc=$CLAUDE_RC)"
printf '| %s | %s | %s | %s | %s%s | %s | %s | %s | %s | %s |\n' "$DATE" "$COMMIT" "$TASK" "$RUN" "$RESULT" "$ERR" \
  "$(get in)" "$(get out)" "$(get tools)" "$MIN" "$(get cost)" >>"$HERE/RESULTS.md"
tail -1 "$HERE/RESULTS.md"
[ "$RESULT" = pass ]
