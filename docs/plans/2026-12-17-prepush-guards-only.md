# Plan: pre-push runs the guards only (DEC 2026-12-16 item 2)

Lane B (the pre-push hook is a guard file; tests leave the push). Fresh plan review before code (Default 7). Rule
freeze: lifted for DEC 2026-12-16 items 1-4 (docs/DECISIONS.md, 2026-12-16 row).

## Problem
A push of a non-default branch runs `scripts/check.sh --fast` (caps, pointers, changed self-tests, lint, release guard,
project checks), then the content check. CI runs the full lane again (check.yml; private repos:
reusable-local-checks.yml). Goal: a simple change pushes fast.

## Designs (simplest first)
1. Drop the check.sh call for a non-default branch; call the guards in the hook. One file. Chosen.
2. A `--guards` lane in `scripts/check.sh`. Rejected: another session owns check.sh now.
3. A new `scripts/push_guards.sh`. Rejected: one more file for about 30 lines.

## Choice: design 1 (push of a non-default branch)
- Content check: unchanged (`check_content.py --all --push --require-denylist`).
- gitleaks on the pushed commits (`--log-opts "<lsha> --not <remote refs> [rsha]"`; a URL remote: `--remotes`). Any
  non-zero exit blocks; so does a pushed object that is not a commit. gitleaks older than 8.19: `gitleaks detect`.
  Missing: a `SKIP  gitleaks` line, no block (today the fast lane does not run it).
- `nipr_guard.py` and `fleet_guard.py` on the whole tree, behind a copy of check.sh `nipr_on` (an error runs them);
  elsewhere `fleet_guard.py --only lessons` when docs/LESSONS_LEARNED.md exists.
- Guard self-tests, when the push (its commits, plus the work tree against HEAD; a git error: all) changes a file of the
  guard's check.sh `selftest` set; a FAIL blocks: content check, nipr_guard, fleet_guard, check_settings, worker_guard,
  agy_pretool_guard, the hook itself.
- Push to main, master or a default branch: unchanged (`check.sh` full lane). Token-log push: unchanged.
- Receipt: the Stop guard wants a passing check.sh receipt; the agent runs `scripts/check.sh --fast` before the turn
  ends (deliver "Check lanes"). Text: deliver step 2 and "Check lanes". Follow-up (check.sh owner): its header line 6.

## Risks
- A broken non-guard self-test shows in CI, not at push. Accepted by the DEC; the full lane stays the merge gate.
- An app's `scripts/check.local.sh --fast` no longer runs at push; CI runs it. A secret or recon check only there
  loses its push-time block: none known; the change note says so.
- PRE-EXISTING: the guards scan the work tree, not the pushed commit (as today).

## Test
Hook self-test with stub guards in a temp repo: routing (branch = guards, default branch = check.sh); gitleaks exit 1 and
2 block, missing = SKIP, old version = detect, URL remote = `--remotes`; nipr_on on/off/error; a changed or committed
guard runs its self-test and a FAIL blocks. Guard detection proof: each guard's own self-test. Time before/after on the
same commit. Stop guard: block after a guards-only push, pass after `check.sh --fast`.
