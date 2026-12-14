# Fleet audit 2026-12-14 (kit report)

Plan: [2026-12-14-fleet-audit.md](../plans/2026-12-14-fleet-audit.md). Steps: `.claude/skills/audit/full-audit.md` ("Fleet audit"). Session: one orchestrator and 9 repo workers (4 strong, 5 standard tier). All times UTC; as-of 2026-12-14 16:30 unless stated. Machine for local timings: 4 cores, shared with the other audit agents; heavy runs were serialised with one `flock` lock. No baseline was written.

## Per-repo reports (all merged or in review)

| Repo | Report | PR |
|---|---|---|
| archimedes_lever | [docs/reviews/2026-12-14-bloat-audit.md](2026-12-14-bloat-audit.md) | #567 (merged) |
| anax | `docs/reviews/2026-12-14-bloat-audit.md` | rhope-ops/anax#399 |
| archon | same path | rhope-ops/archon#126 (merged) |
| ion | same path | rhope-ops/ion#314 |
| kanon | same path | rhope-ops/kanon#438 |
| schima | same path | rhope-ops/schima#135 (merged) |
| nomos | same path | rhope-ops/nomos#55 (merged) |
| poros | same path | rhope-ops/poros#52 (merged) |
| chrysos | same path | rhope-ops/chrysos#50 (merged) |

No repo opened a proposals PR: every saving found is in product code that needs a design choice, in a kit or guard file (proposal only), or is a settings change.

## Fleet metrics

Kit version from `.check.lock` "commit" on each main (measured 15:45). The audit brief said "every repo on v2.1.0"; that was not true at the start. The coordinator opened v2.1.0 syncs for anax, archon, ion and schima during the audit.

| Repo | Kit | Lock | Caps WARN | Branches without PR | Failed jobs with a failed step, 7 d (local-checks / ps51) | Fix-of-a-fix |
|---|---|---|---|---|---|---|
| archimedes_lever | 2.1.0 | n/a | AGENTS.md cap, approval quote | 2 | n/a (hosted) | 98.8 % of fix commits |
| anax | 2.0.0 | PASS | AGENTS.md cap | 2 stale | 65 / 2 | not computed |
| archon | 2.0.0 | PASS | AGENTS.md cap, approval quote | 4 | 11 / 26 | 100 % |
| ion | 2.0.0 | PASS | AGENTS.md cap, approval quote | 6 | 38 / 25 | 98 % |
| kanon | 2.1.0 | PASS | AGENTS.md cap | 6 | 66 / 25 | 98.5 % |
| schima | 2.0.0 | PASS | AGENTS.md cap | 4 | 23 / 9 | 90 % |
| nomos | 1.7.1 (18 tags behind) | FAIL until `--kit-install` | 54 | 1 | - / 6 | 100 % (13) |
| poros | 1.7.1 | FAIL until `--kit-install` | 56 | 1 | - / 5 | 100 % (16) |
| chrysos | 1.7.1 | FAIL until `--kit-install` | 56 | 1 | - / 5 | 100 % (14) |

- Files changed per kit change: median 5, p90 18, max 125 (389 merged kit PRs, 2026-11-14 to 12-14; `gh api repos/rhope-ops/archimedes_lever/pulls/<n> --jq .changed_files`).
- Fix-of-a-fix with the brief's method (a fix commit that touches a file changed in the 7 days before) is 90 to 100 % in every repo: at this churn it equals the fix rate and carries no signal. Proposal: retire it, or count only commits whose message names an earlier commit or PR.
- Failed-job counts: `python3 excess2.py` over `jobs.json` (jobs of 2026-12-07 to 12-14 from `gh api repos/rhope-ops/<repo>/actions/runs/<id>/jobs`; a job counts when one of its steps failed). nomos, poros and chrysos have no local-checks workflow (-).
- Defects found per check: failed local-checks jobs used 25.3 runner-hours in 7 days (anax 6.3, kanon 9.1, ion 4.6, archon 4.3, schima 0.9). In 25 sampled failed logs per repo, the failing top-level step was "project checks" in 24/25 (anax), 25/25 (kanon), 22/25 (ion), 18/23 (schima). The local-checks workflow started on 12-08, so 12-08 and 12-09 (112 of 116 runs failed) were bring-up.
- Mutant kill rate: not measured in this audit.

## Part A: measured speed audit

### Runner overlap (A2), all repos

Source: 1,369 jobs of the `local-checks`, `ps51` and `check` workflows, 2026-12-07 to 12-14, from `gh api repos/rhope-ops/<repo>/actions/runs/<id>/jobs` (script in the session scratch folder). For each self-hosted job: the mean number of other self-hosted jobs running during it; slowdown = duration / median duration of the same repo and job when alone.

| Runner | Jobs | 1 other job: median / p90 | 2+ other jobs: median / p90 |
|---|---|---|---|
| Old runners (until 12-11) | 940 | 1.06x / 2.66x (n=321) | 1.21x / 1.88x (n=150) |
| Runner VM (from 12-11) | 170 | 1.23x / 1.62x (n=17) | **1.98x / 5.54x (n=35)** |

- Peak: 7 self-hosted jobs at the same time. Self-hosted job time: 63.1 h in 7 days.
- On the VM (successful jobs only, overlap counted among VM jobs, alone baseline of 3 or more runs): 2+ other jobs median 2.16x, p90 7.89x (n=11); overlap added about 3,600 runner-seconds in 3.5 days (29 jobs), about **7,100 runner-seconds per week**. The slowdown is measured (small sample, medium confidence). The saving from queueing is guessed: queueing trades contention for queue wait, so time to a green check may not fall; it does stop the timeouts below. Method: `excess2.py` (below).
- Timeouts caused under overlap: kanon T20 and T21 at the 180 s limit (7 in 5 days; tests still passing cases when stopped), ion regex aborts (below). Cause "overlap": measured for the slowdown, guessed for each single timeout.

### Ranked table (seconds saved per week)

Runs per week: CI runs of that workflow, 2026-12-07 to 12-14. "Weaker" = a higher limit, a dropped case, a narrower pattern or a new skip (needs the Administrator's yes).

| # | Fix | Where | s/run | Runs/wk | s/week | Cost | Weaker | Cause |
|---|---|---|---|---|---|---|---|---|
| 1 | Queue self-hosted jobs on the runner VM (one shared runner group or label, or more vCPUs) | runner settings | per job, 2.16x median at 2+ overlap | ~430 jobs | ~7,100 runner-s (not time to green) | settings, Administrator | no | slowdown measured (n=11/29); saving guessed |
| 2 | Run bandit once on the runner: the workflow step and check.sh both run `bandit -r scripts/ -ll` | kit `reusable-local-checks.yml:169`, `scripts/check.sh:536` | 13-18 for the workflow step (median per repo); the check.sh copy runs in parallel and is not timed | 328 | ~5,200 only by dropping the workflow step (option B) | small kit PR | yes: option B drops the pinned copy (check.sh skips bandit when it is missing); option A (skip the check.sh copy) is a new skip and saves CPU, wall time not measured | step time measured |
| 3 | ion: warm the compiled regexes once at module load (stops 4 aborts/week of `RegexMatchTimeoutException` at the product 250 ms limit, `src/PiiEngine.psm1:73`, uncaught at `:802`); then run Run-Tests beside the lint again (`check.local.sh`) | ion product code + `check.local.sh` | 297 per abort; 27 per run | 62 | ~1,190 + ~1,670 | small | no (limit kept) | aborts measured (4 in 45 logs, plus 1 on ion#314 today, lane 101.9 s); saving of step 2 guessed |
| 4 | anax: 9 fixed `Start-Sleep -Seconds 1` in `tests/tools_unit.ps1` (62.6 s alone); prove their reason first | anax tests | up to 9 | 150 | up to 1,350 | small | no, if no case drops | waits measured; reason not found |
| 5 | Sync kit v2.1.0 to anax, archon, ion, schima (`.anax-cache` warm-up, C1) | sync PRs (coordinator, open) | one re-run (~300) per race | ~2-3 races/wk measured | ~600-1,200 | in progress | no | measured (archon 2/2 parallel runs, schima#135, ion 2) |
| - | Done: kanon#433 T20 test change (no case dropped) | kanon tests | ~30 | 131 | ~3,900 | merged 12-14 13:24 | no | measured (T20 88-105 s to 61.5 s) |
| - | kanon T21: short PATH as in #433 | kanon `tests/ps/Test-T21.ps1` | 2-3 (pwsh 7) | 131 | ~260-390 | ~1 h | no | measured on pwsh 7, guessed on 5.1 |
| - | kanon T20/T21/T24 timeouts force job re-runs | overlap (row 1) | ~221 | ~1.4/wk | ~300 | row 1 | no (a higher limit would be yes: not proposed) | timeouts measured, cause guessed |
| - | PowerShell telemetry: no check script or workflow sets `POWERSHELL_TELEMETRY_OPTOUT=1` (kit `scripts/code_standard.py:347`, reusable workflows, anax/ion/archon wrappers; only kanon `tests/run_rounds.sh:52,81`) | kit + repos | not measured | all pwsh runs | unknown | 1 line each | no | gap measured; the proxy refused about 16 connections to the telemetry host during this audit |

### Limits and margins (A5)

| Item | Where | Margin | Note |
|---|---|---|---|
| anax local-checks lane | kit `reusable-local-checks.yml:134` `CHECK_DEADLINE` 1,080 s | max passing 957.5 s (11 %) | anax project checks median 230 s (12-10) to 484 s (from 12-11) |
| ion local-checks lane | same | 1 run hit 1,080 s (job 150678022386) | lane median 296.8 s, p90 516.6 s |
| kanon ps51 tests | kanon `tests/ps/Invoke-Ps51.ps1:97` (kanon file, not kit) 180 s per test | T20 now 61.5 s | comment "slowest about 15 s" is out of date |
| ion regex | ion `src/PiiEngine.psm1:73`, `Ion-BreachWorkbench.psm1:53` 250 ms (product) | first call 40.7/53.1/62.7 ms (min/median/max, 20 processes): 4.0x | plan lead said "a guard in Run-Tests.ps1": refuted |
| archon regex | archon `Archon.Common.ps1:22` 250 ms | not seen failing | guessed risk |
| ps51 job | kit `reusable-ps51.yml:60` 15 min | max 695 s (archon) | ok |

### TIME lines (A4)

| Repo | Full lane (CI) | Slowest step |
|---|---|---|
| ion | median 296.8 s, max 1,094.5 s (45 logs) | project checks median 274.7 s (Run-Tests 217 of 247 s) |
| anax | Repo checks step 212/392/961 s (min/median/max) | project checks |
| kanon | project checks 135-153 s (59 logs) | project checks; no per-group times in `tests/run.sh` |
| archon | 51 s alone, 130-553 s busy (12-12) | project checks |
| schima | median 77 s (min 46, max 670) | project checks |
| kit | 54.7 s local (`CHECK_ALL=1`) | cli_tests self-test 44.5 s (serial; xdist declined 2026-12-04) |

## Part B: Antigravity (AG) parity

Measured in fresh clones. Kit v2.1.0 (PR 560) fixes: the AG guards are installed at SessionStart in cached mode, PreToolUse denies when its guard is missing, and the `dod-gov-ps` pointer is gone. v2.1.0 release smoke passed on Linux and Windows (run 49316595733).

| Gap | Repos | Mode | Status / proposed fix |
|---|---|---|---|
| `scripts/agy_pretool_guard.py`, `agy_stop_guard.py` missing; AG PreToolUse fails open on a non-zero exit | anax, archon, ion, schima | cached | fixed in kit v2.1.0, not synced (sync PRs open) |
| No `.agents/hooks.json` at all: AG has no guard, no Stop gate, no check-in | nomos, poros, chrysos | cached (v1.7.1) | closed by a v2.1.0 sync |
| `.agents/rules/powershell-dod365.md:11` names skill `dod-gov-ps` (exists nowhere) | anax, archon, ion, schima | any | fixed in kit v2.1.0, not synced |
| AG SessionStart sends `session_checkin.sh` output to /dev/null; Claude shows it | all | both | open in v2.1.0 (kit) |
| Nothing runs `scripts/ag_setup.sh`: AG gets 0 skills until a person runs it (Claude gets 13) | all | both | open in v2.1.0 (kit) |
| AG SessionStart has no `first_use_check.py`; AG Stop has no `stop_check.py` | all | both | open in v2.1.0 (kit) |
| AG Stop allows the stop when its guard is missing | all | cached | open in v2.1.0 (kit; by design "say when missing") |
| `ag_setup.sh` cached branch is dead (the cache has no skills folder) | archon, all cached | cached | kit: fix or drop the branch (keep what AG uses) |
| `.agents/rules/usage-log.md:11` names `scripts/token_log.py`; a cached install does not write it | kanon, all cached | cached | kit: point to `scripts/kit token_log` |
| Hook commands `cd ..` assume AG runs them from `.agents/` | all | both | not verified |
| `.claude/agents/` (7-8 agents) have no AG copy | all | both | design decision |

## Part C: findings from the v2.0.0 syncs

1. **Shared cache race (C1).** Fixed in kit v2.1.0 (warm once, PR 562); synced in kanon only. Seen again today: archon (2 of 2 runs that ran both page steps in parallel; the plan's "a re-run passed in archon" is not what the logs show: attempt 2, job 151662117389, failed the same way), schima#135 (re-run passed), ion (2). Anax review: v2.1.0 adds no file lock; 3 paths stay open (warm-up failure, app tests that fetch in parallel, the `dest.unlink()` branch). Question 9.
2. **Whole-tree lints (C2).** ion fixed by ion#313 (`tests/Lint.ps1:27` uses `git ls-files`). No other repo has a lint that walks the whole tree. Kit `scripts/worker_guard.py:503` (`rglob('*')`, skips only `.git` and worktrees) walks without skipping `.anax-cache` (kit; a candidate, not measured as a fault).
3. **Required checks (C3).** `gh api repos/rhope-ops/<repo>/rules/branches/main`:

   | Repo | Required |
   |---|---|
   | archimedes_lever | `checks` |
   | anax | `runner / ps51`, `runner / local-checks` |
   | archon, ion, kanon, schima | `runner / ps51` only |
   | nomos, poros, chrysos | `run-ps51 / ps51` only |

   Effect (measured, merged PRs 2026-12-07 to 12-14 whose head had `runner / local-checks` = failure and no success): kanon 31 of 84, anax 19 of 91 (all #344-#365, before its ruleset listed local-checks; to confirm), ion 14 of 58 (incl. #312 sync, #313), schima 11 of 61, archon 6 of 85. Query: `gh api "repos/rhope-ops/<repo>/commits/<head sha>/check-runs?check_name=runner%20/%20local-checks"`. Question 2.
4. **Release-merge gap (C4).** v2.1.0: release PR 565 was open 94 s and no PR merged in that window (measured). The gap did not recur. Question 10.
5. **Soft warnings (C5).** AGENTS.md cap: kit text about 2,311-2,333 tokens (max 1,920), whole file over 2,400 in every v2 repo; it only warns. DECISIONS approval quote: kit, ion, archon. Rule census (kit report): 25 rules; enforced 10 (4 in part), procedure 8, the model does it anyway 0, evidence it changed an outcome 4, no evidence 4. Rule freeze: proposals only, in the kit report.

## Part D: leftovers

| Item | Result | Next |
|---|---|---|
| D1 guard self-protection | Confirmed: neither guard blocks a write to 11 guard paths (Write, Edit, Bash redirect, `sed -i`; AG edit tools and `run_command`). Controls are blocked. `scripts/check_content.py:168,365,369,405`, `scripts/agy_pretool_guard.py:408`. Later layers: `check_lock.py --verify` (synced repos, after the write), `reviewer.md:19` | Question 6 (a guard tightening: Lane A, allowed in the freeze) |
| D2 schima `.check` lines 18-19 name `scripts/gov/paste/` | path removed 2026-12-05/07; pattern matches nothing; removing it weakens nothing | proposal (guard file) |
| D3 schima `docs/SPEC.md:73` | says `engine-v60` and `scripts/build_paste_bundles.py`; current `engine-v87`, script gone (also lines 6, 102) | docs PR after the freeze |
| D4 kanon README link check | passes with `markdown-it-py`; fails `ModuleNotFoundError: No module named 'markdown_it'` without it; `tests/run.sh:215` hides the cause | kanon: print the import error |
| D5 kit-install after a sync | check-in tests only that lock files exist, not their hashes (`scripts/session_checkin.sh:279-283`); `check.sh --fast` then fails "kit package"; the Claude SessionStart hook re-installs, so the gap is the session that did the sync | proposal: check-in runs `kit --verify` and prints the install line |
| D6 round e-mail trash timing | Kanon holds both texts: kanon `.claude/skills/round/PROJECT.md:21` "when all results are on origin/main" (the Administrator, 2026-12-14, scope kanon); kit-owned kanon `docs/rules/rounds.md:5` "after intake" (AGENTS.md Default 6 points to it, and it ranks above a skill PROJECT.md) and kit `.claude/skills/round/SKILL.md:54`. A real conflict | Question 11 |
| D7 ion#313 "project checks" FAIL | in attempt 2 tests and lint were clean; the failing line is above `check.sh`'s 25-line tail (ion v2.0.0 `scripts/check.sh:801`; kit main `:813`); app ui checks failed with WinError 5 in the same job. Cache as the cause: guessed | Question 8 |

## Done, not done, drift

- Done: `kit.config.json` `fleet.last_audit` = 2026-12-14; `.check.state.json` `audit.last_audit` = this audit (commit 6db66c8e, the kit report); plan checklist boxes.
- Not done: the `docs/tools.md` retire / shrink / keep lines are drafted in the kit report ([2026-12-14-bloat-audit.md](2026-12-14-bloat-audit.md)) and not applied: "retire" lines are removal proposals that need your yes. `docs/tools.md` also has 5 rows for deleted files and no row for 12 scripts.
- Blocked: the project log row; the private log repo `rhope-ops/logs` is not reachable from this session (check-in TOKEN LOG line).
- Drift from the plan: no proposals PR was opened in any repo (the plan asks for one per repo with the top 5 savings). Every saving found is product code with a design choice, a kit or guard file, or a settings change; workers may not edit guard files. Clean test-only candidates: kanon T21 short PATH, kanon D4 import-error message (Question 16).
- Not measured: mutant kill rate; skill use per session (no session-event tool in the worker sessions); the CI cost of the anax Playwright install tests.

## Method: runner overlap

`excess2.py` (session scratch, summarised): load the jobs; keep self-hosted jobs on the runner VM with conclusion success and a duration over 5 s; for each job, overlap = (sum of seconds that other VM jobs ran during it) / its duration; alone baseline = median duration of the same repo and job name with overlap under 0.25 (at least 3 runs); excess = duration minus that median for jobs with overlap 0.25 or more; per week = excess / span in days x 7. The first pass (all self-hosted jobs, both runners, baseline of 2) gave larger numbers (26,000 s/week) and is not used.

## Questions for the Administrator

Each: options, REC first.

1. **Runner overlap (A2, row 1).** A (REC) queue the self-hosted jobs on the VM: one runner group or label shared by the repos, so at most N jobs run; B add vCPUs to the VM; C leave it.
2. **Required checks (C3).** A (REC) require `runner / local-checks` on archon, ion, kanon and schima, as anax does (needs your exact words for each ruleset); B leave ps51 only.
3. **Duplicate bandit (row 2).** A (REC) keep the workflow step (hash-pinned) and let `check.sh` skip its own bandit when the workflow sets a flag (a new skip: needs your yes); B drop the workflow step (weaker: check.sh skips when bandit is missing); C keep both.
4. **Telemetry opt-out.** A (REC) set `POWERSHELL_TELEMETRY_OPTOUT=1` in the kit reusable workflows, `check.sh` and `code_standard.py` now, as a tightening of hard rule 2 (fewer outbound calls; Lane A); B after the freeze; C leave it.
5. **ion regex aborts (row 3).** A (REC) warm each shared compiled regex once at module load, in a catch (limit kept); B warm-up in `tests/Run-Tests.ps1` only (fixes CI, not a busy device); C catch the timeout at `PiiEngine.psm1:802`.
6. **D1 guard self-protection.** A (REC) deny writes to kit-owned guard paths in synced repos (from `.check.lock`), kit repo open; B deny everywhere with a named override; C leave it to review. Who: A (REC) the orchestrator in a Lane A guard PR with a fresh review; B a worker with explicit leave in its brief.
7. **AG parity left in v2.1.0.** A (REC) run the `ag_setup.sh` skills copy at AG SessionStart and add `first_use_check.py`; keep the check-in output discarded until it is known how AG shows hook output; B also show the check-in output; C leave it.
8. **check.sh failure output (D7).** A (REC) print every `FAIL` line of a failed step plus the last 25 lines; B raise the tail length; C leave it.
9. **Cache race left after v2.1.0 (C1).** A (REC) anax `fetch_file` accepts a destination with the right SHA-256 when the replace fails (engine release); B a file lock; C nothing.
10. **Release-merge gap (C4).** A (REC) skip: it did not recur in v2.1.0; B pre-merge check; C ruleset; D merge lock.
11. **Round e-mail timing (D6).** Kanon's `docs/rules/rounds.md:5` (kit-owned, higher rank) says "after intake"; its round PROJECT.md says "when results are on main". A (REC) after the freeze, add a kanon Project rule line that states the exception, so the higher-rank text matches your 12-14 choice; B change the kit text to "when results are on main" fleet-wide; C align kanon to "after intake".
12. **Sync nomos, poros, chrysos to v2.1.0 (18 tags behind; closes AG hooks, cache race, 54-56 warnings).** A (REC) sync now, as for the other 4 repos; B after 2026-12-24.
13. **anax lane margin (11 %).** A (REC) measure and speed up (tools_unit waits, Playwright install tests) without a limit change; B raise `CHECK_DEADLINE` (weaker); C leave it.
14. **kanon main baseline for ps51 and local-checks (workflow file).** A (REC) a weekly scheduled run on main; B run on every push to main (~82 runs/week each, more overlap); C no change.
15. **Stale branches.** A (REC) delete the superseded `claude/kit-1-14-0-sync` (archon, schima; PRs closed) and archon `tests-windows` (merged); turn the anax branch-cleanup workflow on again; B keep them.
16. **Proposals PRs (drift).** A (REC) open the two clean test-only changes (kanon T21 short PATH, kanon D4 import-error message) as small Lane A PRs with a fresh review; B keep everything as proposals in the reports.
