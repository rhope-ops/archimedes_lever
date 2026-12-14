# Fleet audit with a measured speed audit (plan, 2026-12-14)

Status: approved scope, not started. Start: in a fresh session, after the AG parity kit PR (branch `claude/ag-parity-2026-12-14`) merges and its release syncs. Owner: the Anax Phase 2 coordinator writes this plan; a fresh audit session runs it.

## Scope and decisions

- DEC (the Administrator, 2026-12-14 about 06:40 CT; scope: this audit): the full fleet audit runs after the kit coordinator's batch is done and the v2.0.0 sync PRs merge. The batch ended 2026-12-14 13:20 UTC, except the AG parity PR.
- The Administrator, 2026-12-14: "For the fleet audit: include a measured speed audit of every DoD365 repo, using the method and leads the coordinator session sent you on 12-14. Rank fixes by seconds saved per week; never weaken a check without my yes."
- The Administrator, 2026-12-14 (relayed by the kit coordinator): "AG needs those to function. there is no gov device session, ever. ensure AG can operate just like you, so don't strip what it uses."
- Repos: archimedes_lever (kit), anax, archon, ion, kanon, schima, nomos, poros, chrysos.
- Steps: `.claude/skills/audit/full-audit.md` (Steps 1 to 5 and "Fleet audit"), plus parts A, B and C below.
- Removals, and every change to an instruction or guard file, are proposals (full-audit.md "Rules for the auditor"; AGENTS.md hard rule 8). A higher time limit or a dropped test case is a weaker check: it needs the Administrator's yes.
- Rule freeze until 2026-12-24 (AGENTS.md Project rules): the audit writes reports and proposals; it changes no rule text before the freeze ends, except a fix or tightening of a guard.

## Part A: measured speed audit (every repo)

Source: the kit coordinator session (Claude Code optimization), messages of 2026-12-14 12:52 and 12:55 UTC (CI job logs through `gh api`; 47 ps51 jobs; about 2,400 ion and anax jobs; T20 profiled under pwsh 7). Measure; do not guess. Label each cause "measured" or "guessed".

1. Per-test and per-step durations from CI logs over many runs (runs, then jobs, then logs; the gap between result lines, and step times). Give min, median and max per test, and the margin to each time limit.
2. Runner overlap: job start and end times across all repos on the shared runner VM (one runner per repo on one VM). Measure the slowdown when 2 or more jobs overlap.
3. Profile the slowest tests locally (pwsh 7 with `POWERSHELL_TELEMETRY_OPTOUT=1`). Find repeated expensive setup: the same script started many times, large payloads loaded again on each call, full fake-site builds repeated, fixed waits, retries, polling.
4. Read the `TIME full lane ... slowest:` line in each repo's local-checks logs; rank the slowest steps.
5. Find old limits, out-of-date comments and timing guards (for example 250 ms regex time limits) that fail on a slow or busy computer.
6. Output: one ranked table: seconds saved per run x runs per week = seconds saved per week; the cost to fix; whether any check gets weaker (yes needs the Administrator's yes).

Leads (measured 2026-12-14; confirm each, then rank):

- kanon T20: 80 to 100 s alone, 170 to 188 s when ion and anax local-checks run at the same time; timed out twice at its 180 s limit. It starts `scripts/gov/Kanon-T20-provision-r9.ps1` 38 times and the T19 script 12 times (47 of 48 s under pwsh 7); each call loads a 261 KB payload again. kanon#433 changes only the test (no case dropped). T21 and T24 also stall under load (T24 once printed nothing for 180 s).
- Local pwsh 7 profile of T20 (50.3 s total): line 181 first full create 4739 ms (672 posts); lines 302 to 333, 4 creates 1395 to 2272 ms; T19 script, 12 calls 27 to 292 ms; lines 421 to 514, 14 re-runs on a built site about 1000 ms each; lines 537 and 569 to 613, 8 full creates 1252 to 2690 ms; the fake handler is about 20 % of the time.
- kanon ps51 runs (seconds; F = time limit): run 49003434141 T20 170 / 181F, T24 180F / 63; runs 48998095662, 48995462918, 48991193615 T20 105, 96, 88; run 48988698899 attempt 1 T20 188F, T21 183F, attempt 2 T20 90. Earlier runner (12-09 to 12-10, 36 runs): T20 74 to 117 s (median 78). The full 47-row table is in the kit coordinator session.
- `Invoke-Ps51.ps1:97`: the limit comment says "slowest about 15 s" (out of date).
- ion local-checks: a 250 ms ReDoS regex guard in `Run-Tests.ps1` timed out twice on the VM while other jobs ran; it passed on a re-run with no overlap.
- ion check.sh TIME line: pre-push self-test 151.9 s, project checks 146 to 218 s, fleet_guard self-test 123.8 s, nipr guard 91.9 s, in a 336 s lane. On 2026-12-14 (v2.0.0 sync, job 151658014158): 516.6 s lane, project checks 413.4 s.
- Runner design: per-repo runners on one VM run up to 4 jobs at once. Concurrency groups cannot span repos; one org-level runner or a shared label would queue the jobs. That is a settings change for the Administrator.
- kanon ps51 runs only on `pull_request` and `workflow_dispatch` (`ps51.yml:6`), so main has no baseline runs.
- PowerShell telemetry: a run without `POWERSHELL_TELEMETRY_OPTOUT=1` tries `dc.services.visualstudio.com` (4 blocked tries in the kit sync dry run; seen again in this session). Check the check scripts and the runner environment.

## Part B: Antigravity (AG) parity (every repo)

From the kit coordinator, 2026-12-14 13:13 UTC. Measured gap: anax, ion, archon and schima (v2.0.0, mode cached) have `.agents/hooks.json`, but `scripts/agy_pretool_guard.py` and `agy_stop_guard.py` are not in git and nothing installs them for AG; AG's SessionStart runs `session_checkin.sh` with its output discarded. `.agents/rules/powershell-dod365.md` names a `dod-gov-ps` skill that exists nowhere.

1. In each repo, in cached and tracked mode, every path that `.agents/hooks.json`, `.agents/rules` and `ag_setup.sh` name exists and runs in a fresh clone.
2. AG gets the same skills and guards as Claude: compare the Claude hook list (`.claude/settings.json`) with the AG hook list, and the skills each host can load.
3. Report each gap with the path, the mode and a proposed fix. Do not strip anything AG uses.

## Part C: findings from the v2.0.0 syncs (2026-12-14)

1. Shared cache race (measured): `check.sh` runs "app html build", "app ui checks" and the project checks in parallel; all download into the same `.anax-cache/`. On Windows, `os.replace` fails with `[WinError 5] Access is denied` (archon job 151655656221, ion job 151658014158). A re-run passed in archon. Candidate fixes: `anax_app.py` `fetch_file` accepts a destination that already has the right SHA-256 when the replace fails; or run the 2 page steps one after the other.
2. Whole-tree lints on Windows (measured in ion): `Get-ChildItem -Recurse` lists dot-folders on Windows but not on Linux, so ion's `tests/Lint.ps1` linted the 26 cached engine scripts (80 files and 5 findings on the runner; 53 files and 0 findings on Linux). The ion fix is branch `claude/lint-repo-files-2026-12-14`. Check every repo for a lint or scan that walks the tree.
3. Required checks (measured): ion main requires only `runner / ps51`, so the ion sync PR merged with `runner / local-checks` red. List the required checks per repo; a ruleset change needs the Administrator's exact words.
4. Release-merge gap: kit PRs 540 to 543 and 548 merged while the v2.0.0 release PR was open, and `release_guard` refused the tag 2 times. Options (still asked): A ruleset, B pre-merge check, C merge lock, or skip.
5. Soft warnings seen in every sync: the AGENTS.md cap (kit about 2311 tokens, max 1920) and the DECISIONS approval quote. Rank them with the rule census (full-audit.md Step 2, item 14).

## Part D: leftovers from the kit coordinator (2026-12-14 14:32 UTC)

1. Guard self-protection: neither the AG guard nor the Claude guard blocks writes to its own guard files (finding from kit PR 560).
2. schima `.check` lines 18 and 19 still name `scripts/gov/paste/`.
3. schima `docs/SPEC.md:73` names an old build (dated text).
4. kanon `README.md` link check fails locally (pre-existing).
5. Local checks after a kit sync need `scripts/check.sh --kit-install` (anax#394; seen again in ion on 2026-12-14). Nothing warns before the push fails.
6. Round e-mail cleanup: kanon round step 6 keeps "trash the e-mail when results are on main" (the Administrator, 2026-12-14, scope kanon); the kit round skill says right after intake. Decide whether the kit text changes (a proposal; rule freeze).
7. ion tests: tests in `check.local.sh` read `.anax-cache/` while the page steps fill it; check whether this caused the ion#313 "project checks" FAIL (not proved).

## Output

- Per repo: `docs/reviews/2026-12-DD-bloat-audit.md` in that repo (full-audit.md Step 5); the kit report links each one.
- Kit report: `docs/reviews/2026-12-DD-fleet-audit.md`: the "Fleet audit" metrics, the Part A ranked table, the Part B gaps, the Part C status, and one question list (options, REC first).
- Proposals: one PR per repo for the top 5 savings, one commit per item (full-audit.md Step 5.4).
- Budget: about 1 hour of agent time per small repo; stop and report if the scope is larger.

## Checklist

- [ ] AG parity PR merged and released; kanon synced to that tag
- [ ] Fresh audit session started (title "Kit · Fleet audit · 2026-12-DD", tag project:kit)
- [ ] Part A table done, measured causes labelled
- [ ] Part B gaps listed per repo and mode
- [ ] Part C items closed or proposed
- [ ] Per-repo reports and the kit report merged
- [ ] Questions sent to the Administrator in one list
