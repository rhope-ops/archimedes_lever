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

## Decisions in this coordinator (the Administrator, 2026-12-14 about 11:17 CT, question dialog)

- Item 3: "Yes, merge now" for kit #571 at head ad83398, also during the rule freeze. Merged as f6a3fa0.
- Item 2 (ruleset): "3 now, ion after item 5": in "protect main" of archon, kanon, schima, required checks [runner / ps51] become [runner / ps51, runner / local-checks]; ion the same after item 5 merges with local-checks green. The session proxy refuses ruleset writes (HTTP 403), so the Administrator makes the change in the GitHub settings pages.
- Item 1 (runner overlap): "Add vCPUs instead" (option B): keep the per-repo runners; give the VM more cores. The Administrator's action.
- Child 2: fleet sync item 12 (nomos, poros, chrysos to kit v2.1.0). Items 6, 9, 13, 14, 15, 16 go to the next coordinator.
- Items 17 and 18 (relayed by the Anax coordinator: the Administrator, about 10:50 CT, "I approve all of these recommendations"; information, not a Lane B approval): 17 = the session check-in (or the sync) runs `scripts/check.sh --kit-install` when the `.check.lock` commit differs from the installed package (kit, Lane A guard fix with a fresh review; seen in ion, kanon, anax#394); 18 = a notice that changes nothing gets no report or one line; status goes in the hourly check (behavior only). Item 17 goes to the next coordinator handoff with items 6, 9, 13, 14, 15, 16.

## Child 1, part 2: ion Run-Tests speed (the Administrator, 2026-12-14 about 11:50 CT: "do them in the order you think most appropriate")

Start only after ion #316 (item 5) is merged. Same session, same rules as part 1. One PR per step.

- Step A (audit row 3, part 2): in `scripts/check.local.sh`, start `tests/Run-Tests.ps1` at the same time as `tests/Lint.ps1` and the Python checks, not after them. Today it runs only after `wait "$py_pid"` and `wait "$lint_pid"`. Keep every check, every exit code and the output order of the logs (print the logs after all jobs end).
  - Allowed files: `scripts/check.local.sh` only.
  - Done: project checks step time before and after on the same runner (3 runs each, median, from the TIME line or the job log); the same checks run (list them); `runner / local-checks` and `ps51` green.
- Step B: split `tests/Run-Tests.ps1` into 2 groups that run in parallel (for example by test file), with one combined pass/fail count that equals today's total (2,673 tests or the count on main then).
  - First measure: time per test file on the runner or locally (pwsh), and name the 3 slowest. If no split gives a saving of 20 % or more of the Run-Tests time, stop and report the numbers; do not build it.
  - Allowed files: `tests/Run-Tests.ps1`, `scripts/check.local.sh`, and a new helper under `tests/` if needed.
  - Done: the total test count is the same; no test is dropped or skipped; time before and after (3 runs each, median); checks green.
- Both steps: no change to a test's content, a limit or a timeout. Any skip or dropped case is a weaker guard: stop and report it. No design decisions: list candidates with trade-offs. A blocked command or check stops the task. Do not merge. Report to @parent with PR number, head, checks and the before/after times.

## Child 2: fleet sync, item 12 (nomos, poros, chrysos to kit v2.1.0)

- Goal: bring rhope-ops/nomos, rhope-ops/poros and rhope-ops/chrysos from 18 tags behind to kit v2.1.0 (tag `v2.1.0`, commit e2df2f1d), as was done for anax, archon, ion, kanon and schima on 2026-12-14. Closes the AG hook gaps, the shared cache race (C1) and the 54-56 warnings the audit found (`docs/reviews/2026-12-14-fleet-audit.md`, question 12).
- Method: `.claude/skills/kit-update/SKILL.md` in each repo, in full (Read tool). One repo at a time: nomos, then poros, then chrysos. One PR per repo, branch `claude/kit-2-1-0-sync`, made by `scripts/sync_baseline.py` at the `v2.1.0` tag (not kit main: main has unreleased changes).
- Before each repo: list its open PRs and `claude/*` branches; if another writer changed one in the last 60 minutes, skip that repo and report it.
- Allowed files: what the sync writes, plus the repo's own fixes the sync needs (`.claude/skills/<name>/PROJECT.md`, AGENTS.md "Project rules"/"Commands", `.check`, `scripts/check.local.sh`), each named in the PR text with its reason. No product code. No guard weakened: a check that fails after the sync is fixed at its cause or reported, never skipped.
- Done, per repo: `.check.lock` names v2.1.0; `python3 scripts/drift.py` (or the skill's check) clean; `scripts/check.sh` full lane passes locally; its required check (`run-ps51 / ps51`) green on the head; fresh review per the repo's AGENTS.md Default 11; `Review:` line in the PR.
- Known traps (from today's syncs): run `scripts/check.sh --kit-install` after the sync before the checks (audit item 17); attach rhope-ops/anax (and rhope-ops/schima if the repo uses its stub) with read access if app checks fetch from them; built paste files may be stale on main and need a rebuild.
- No design decisions: list candidates with trade-offs. A blocked command or a blocked check stops that repo: report it; do not run it another way and do not change the text to pass. Read each skill you need in full with the Read tool, never by grep or sed.
- Do not merge. After each PR, send @parent one short message: repo, PR, head, checks. A job gets at most one re-run.
