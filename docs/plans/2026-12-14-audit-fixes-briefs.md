# Audit fixes: child briefs (2026-12-14)

Coordinator: session_01PyXpdSjNvogvX8HRtg3Qui. Decisions: `docs/plans/2026-12-14-audit-decisions.md` (all RECs, option A). Evidence: `docs/reviews/2026-12-14-fleet-audit.md`. Mode: narrow (at most 2 children, one after another). Standing rules come from each repo's AGENTS.md and the account preferences; this file does not repeat them.

## Child 1: ion, item 5 (regex warm-up)

- Goal: stop the `RegexMatchTimeoutException` aborts in ion CI (4 in 45 logs, plus 1 on ion#314). Cause measured by the audit: the first match on a cold compiled regex takes 40.7/53.1/62.7 ms (min/median/max, 20 processes), 4.0x of a warm call; under runner overlap it passes the product limit of 250 ms. Audit report rows: Part A table row 3, "Limits and margins" row "ion regex", question 5 option A.
- Fix (option A): warm each shared compiled regex once at module load, inside a try/catch, so a cold-start cost never lands inside a timed match. Keep the 250 ms limit unchanged (`src/PiiEngine.psm1:73`, `Ion-BreachWorkbench.psm1:53`). Do not catch-and-ignore the timeout at `PiiEngine.psm1:802` (that is option C, not chosen).
- Repo and branch: `rhope-ops/ion`, branch `claude/regex-warmup`, base `main` at start.
- Allowed files: `src/PiiEngine.psm1`, the module that holds `Ion-BreachWorkbench.psm1`, and one test file under `tests/` that proves the warm-up runs (a new test or an existing Run-Tests case). Nothing else. Leave `check.local.sh` (the parallel Run-Tests step of row 3) for a later PR.
- Done:
  1. The warm-up runs once per module import (test proves it).
  2. Limit still 250 ms in both files (grep shows it).
  3. `scripts/check.sh` full lane passes locally where it can run; `runner / local-checks` and `ps51` green on the PR head.
  4. `scripts/nipr_guard.py` passes on the changed files (gov-device code: PowerShell 5.1, no new modules, no runspace).
  5. Fresh review per ion AGENTS.md Default 11; `Review:` line in the PR body.
- No design decisions: list candidates with trade-offs.
- A blocked command or a blocked check stops the task: report it; do not run it another way and do not change the text to pass.
- Read each skill you need in full with the Read tool, never by grep or sed.
- Do not merge. Report to the coordinator (send_message to @parent) with the PR number, head commit and check results. A job gets at most one re-run.
