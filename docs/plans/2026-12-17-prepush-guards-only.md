# Plan: pre-push runs the guards only (DEC 2026-12-16 item 2)

Lane B (the pre-push hook is a guard file; tests leave the push). Default 7: this plan gets a fresh review before code.
Rule freeze: the coordinator's brief says the Administrator lifted it for DEC 2026-12-16 items 1-4; the merge confirms it.

## Problem
A push of a non-default branch runs `scripts/check.sh --fast --cached --no-content` (rule caps, pointers, self-tests of
changed scripts, lint, release guard, project checks), then the content check. CI runs the full lane again: public repos
in check.yml, private repos in reusable-local-checks.yml (`bash scripts/check.sh`). Goal: a simple change pushes fast.

## Designs (simplest first)
1. Drop the check.sh call for a non-default branch; call the guards in the hook. One file. Chosen.
2. A `--guards` lane in `scripts/check.sh`. Rejected: another session owns check.sh now.
3. A new `scripts/push_guards.sh`. Rejected: one more file for about 30 lines.

## Choice: design 1 (push of a non-default branch)
- Content check: unchanged (`check_content.py --all --push --require-denylist`).
- gitleaks on the pushed commits: `gitleaks git --redact --no-banner --log-opts "<lsha> --not <remote refs> [rsha]"`, with
  the same remote-ref fallback as `check_identity` (a URL remote: `--remotes`). Exit 1 (leaks) or any other error blocks.
  gitleaks older than 8.19 (no `git` command): `gitleaks detect --log-opts`. A pushed object that is not a commit blocks.
  gitleaks missing: the hook prints `SKIP  gitleaks: not installed` and goes on (today the fast lane does not run it).
- `nipr_guard.py` and `fleet_guard.py` on the whole tree (0.3 s each), behind a copy of check.sh `nipr_on` (an unreadable
  or misspelt `.check` runs the guard); elsewhere `fleet_guard.py --only lessons` when docs/LESSONS_LEARNED.md exists.
- Guard self-tests: when the push changes a file of a guard's set (the same sets as check.sh `selftest` lines), its
  self-test runs and a FAIL blocks: content check (`check_content.py`, `check_content_scan.py`, `check_content_test.py`:
  `check_content.py --test`); NIPR guard (`nipr_guard.py`: `--test`); fleet guard (`fleet_guard.py`,
  `fleet_guard_test.py`, `nipr_guard.py`: `fleet_guard_test.py`); the guards of secrets in tool calls and of the NIPR
  setting (`check_settings`, `worker_guard`, `agy_pretool_guard`: their check.sh sets; code review, 2026-12-17); the
  hook (`scripts/git-hooks/pre-push`: `--test`).
  Changed files: the commits of the push (as check_identity lists them) plus the work tree against HEAD.
- Push to main, master or a default branch: unchanged (`check.sh` full lane). Token-log push: unchanged.
- Receipt: the Stop guard (`agy_stop_guard.py --claude`) wants a passing check.sh receipt. The hook no longer writes one
  on a branch push; the agent runs `scripts/check.sh --fast` before the turn ends (deliver step 2 says so).
Text: deliver step 2 and "Check lanes". Follow-up for the check.sh owner: header line 6 ("each push ... (pre-push)").

## Risks
- A broken non-guard self-test shows in CI, not at push. Accepted by the DEC; the full lane stays the merge gate.
- An app's `scripts/check.local.sh --fast` no longer runs at push. CI runs it (full lane). An app that puts a secret or
  recon check only there loses it at push: none known; listed in the change note.
- `check_settings.py` (it turns the NIPR scan on or off) has no self-test at push; CI runs it. An exception there runs the guard.
- PRE-EXISTING: the guards scan the work tree, not the pushed commit (as today).

## Test
Hook self-test with stub guards on PATH or in a temp repo: lane routing (fast = guards, default branch = full check.sh);
gitleaks exit 1 blocks, exit 2 blocks, missing prints SKIP; a URL remote uses `--remotes`; nipr_on true/false/unreadable;
a changed guard runs its self-test and a failing one blocks. Proof table: each guard's own self-test cases (e-mail,
phone, private key, recon probe) and the wiring cases. Time before/after on the same commit, no stamp. Stop guard:
block after a guards-only push, pass after `check.sh --fast`.
